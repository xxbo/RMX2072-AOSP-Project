"""Bound the MP2650 observation bus; this does not qualify charging."""
from inspect_boot_dt import fdt
from check_m2_resources import normalized_node


def check_m3_charger_observer(data, staged):
    tree = {n['path']: n['properties'] for n in fdt(data, ('**',))['matching_nodes']}
    fabric = '/soc' + ('/display-fabric-lab' if staged else '')
    pins = '/soc' + ('/display-pins-lab' if staged else '') + '/pinctrl@f100000'
    wrapper = fabric + '/geniqup@9c0000'
    host = wrapper + '/i2c@994000'
    device = host + '/charger@5c'
    for path, expected in {
        wrapper: {'compatible': ['qcom,geni-se-qup'], 'reg': [0x9c0000, 0x6000]},
        host: {'compatible': ['qcom,geni-i2c'], 'reg': [0x994000, 0x4000],
               'interrupts': [0, 606, 4], 'clock-frequency': [100000]},
        device: {'compatible': ['realme,rmx2072-mp2650-observer'], 'reg': [0x5c]},
        fabric + '/interconnect@1700000': {
            'compatible': ['qcom,sm8250-aggre2-noc'], 'reg': [0x1700000, 0x33000]},
        pins + '/charger-i2c-state': {'pins': ['gpio12', 'gpio13'], 'function': ['qup5'],
                                     'drive-strength': [2]},
    }.items():
        if any(tree.get(path, {}).get(k) != v for k, v in expected.items()):
            raise ValueError('Charger observer wiring differs: ' + path)
    if set(tree[device]) - {'compatible', 'reg', 'phandle'}:
        raise ValueError('Observer must not carry charger programming or GPIO properties')
    if {p for p in tree if p.startswith(host + '/')} != {device}:
        raise ValueError('Only MP2650 observation may be enabled on this bus')
    if normalized_node(tree, wrapper)['iommus'] != [
            dict(target='/soc/apps-smmu@15000000', args=[0x5a3, 0])]:
        raise ValueError('QUP0 DMA stream differs from source SoC binding')
    clock = '/soc/clock-controller@100000'
    if normalized_node(tree, wrapper)['clocks'] != [
            dict(target=clock, args=[131]), dict(target=clock, args=[132])]:
        raise ValueError('QUP0 wrapper clocks differ from pinned SM8250 IDs')
    native = normalized_node(tree, host)
    expected = {
        'clocks': [dict(target=clock, args=[97])],
        'power-domains': [dict(target='/soc/rsc@18200000/power-controller', args=[0])],
        'interconnects': [
            dict(target=fabric + '/interconnect-qup', args=[0, 0]),
            dict(target=fabric + '/interconnect-qup', args=[3, 0]),
            dict(target='/soc/ufs-fabric-lab/interconnect@9100000', args=[2, 0]),
            dict(target='/soc/ufs-fabric-lab/interconnect@1500000', args=[33, 0]),
            dict(target=fabric + '/interconnect@1700000', args=[2, 0]),
            dict(target='/soc/ufs-fabric-lab/interconnect@163d000', args=[1, 0])],
    }
    if any(native.get(k) != v for k, v in expected.items()):
        raise ValueError('SE5 clock/power/ICC providers differ from pinned SM8250 wiring')
    if 'dmas' in tree[host]:
        raise ValueError('Observer requires the bounded PIO-only SE5 profile')
    ids = {n['phandle'][0]: p for p, n in tree.items() if 'phandle' in n}
    if [ids.get(x) for x in tree[host].get('pinctrl-0', [])] != [pins + '/charger-i2c-state']:
        raise ValueError('Charger observer must use bounded native TLMM pins')
    for path in ('/soc/i2c@994000', '/soc/qcom,qupv3_0_geni_se@9c0000'):
        if tree.get(path, {}).get('status') != ['disabled']:
            raise ValueError('Legacy SE5/wrapper must stay disabled after OEM overlay')
    return dict(bus='SE5 0x994000', address=0x5c, gpio=[12, 13], rate_hz=100000,
                read_only=True, charging_control=False, hardware_result='NOT RUN')
