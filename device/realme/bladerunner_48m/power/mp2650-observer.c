// SPDX-License-Identifier: GPL-2.0-only
/*
 * RMX2072 MP2650 bring-up: observe inherited state before implementing control.
 * Register addresses/ADC scaling: MPS MP2650 Rev 1.0 and the board's official
 * oppo_mp2650 driver. No reset, charge enable, watchdog kick, ADC setup, OTG,
 * hidden-register sequence or GPIO operation is performed here.
 * This is deliberately not a power_supply provider: an inherited register
 * snapshot is not qualified online/charging/battery-health information.
 */
#include <linux/device.h>
#include <linux/i2c.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/of.h>
#include <linux/slab.h>
#include <linux/sysfs.h>

struct mp2650_observer {
	struct i2c_client *client;
	struct mutex lock;
};

/* Omit 0x14: do not consume the fault latch while investigating ownership. */
static const u8 observed_regs[] = {
	0x00, 0x01, 0x02, 0x03, 0x04, 0x08, 0x09, 0x0a, 0x0b,
	0x0f, 0x12, 0x13, 0x15, 0x16, 0x17, 0x1c, 0x1d, 0x1e, 0x1f,
};

static int mp2650_snapshot(struct mp2650_observer *obs, u8 *regs)
{
	int i, value;

	mutex_lock(&obs->lock);
	for (i = 0; i < ARRAY_SIZE(observed_regs); i++) {
		value = i2c_smbus_read_byte_data(obs->client, observed_regs[i]);
		if (value < 0) {
			mutex_unlock(&obs->lock);
			return value;
		}
		regs[observed_regs[i]] = value;
	}
	mutex_unlock(&obs->lock);
	return 0;
}

static ssize_t snapshot_show(struct device *dev, struct device_attribute *attr,
			     char *buf)
{
	struct mp2650_observer *obs = dev_get_drvdata(dev);
	u8 regs[0x20] = {};
	int i, ret, len;

	ret = mp2650_snapshot(obs, regs);
	if (ret)
		return ret;
	len = sysfs_emit(buf, "read_only=1 adc_freshness=unqualified");
	for (i = 0; i < ARRAY_SIZE(observed_regs); i++)
		len += sysfs_emit_at(buf, len, " reg%02x=%02x",
				     observed_regs[i], regs[observed_regs[i]]);
	len += sysfs_emit_at(buf, len, "\n");
	return len;
}
static DEVICE_ATTR_RO(snapshot);

static struct attribute *mp2650_attrs[] = {
	&dev_attr_snapshot.attr,
	NULL,
};
static const struct attribute_group mp2650_group = {
	.attrs = mp2650_attrs,
};

static int mp2650_observer_probe(struct i2c_client *client)
{
	struct mp2650_observer *obs;
	u8 regs[0x20] = {};
	int i, ret;

	if (client->addr != 0x5c ||
	    !i2c_check_functionality(client->adapter, I2C_FUNC_SMBUS_READ_BYTE_DATA))
		return -ENODEV;
	obs = devm_kzalloc(&client->dev, sizeof(*obs), GFP_KERNEL);
	if (!obs)
		return -ENOMEM;
	obs->client = client;
	mutex_init(&obs->lock);
	i2c_set_clientdata(client, obs);
	ret = mp2650_snapshot(obs, regs);
	if (ret)
		return dev_err_probe(&client->dev, ret, "MP2650 read-only snapshot failed\n");
	dev_info(&client->dev, "M3CHARGER read_only=1 address=0x5c adc_freshness=unqualified\n");
	for (i = 0; i < ARRAY_SIZE(observed_regs); i++)
		dev_info(&client->dev, "M3CHARGER reg%02x=%02x\n",
			 observed_regs[i], regs[observed_regs[i]]);
	return devm_device_add_group(&client->dev, &mp2650_group);
}

static const struct of_device_id mp2650_observer_match[] = {
	{ .compatible = "realme,rmx2072-mp2650-observer" },
	{}
};
MODULE_DEVICE_TABLE(of, mp2650_observer_match);

static struct i2c_driver mp2650_observer_driver = {
	.driver = {
		.name = "rmx2072-mp2650-observer",
		.of_match_table = mp2650_observer_match,
	},
	.probe = mp2650_observer_probe,
};
module_i2c_driver(mp2650_observer_driver);
MODULE_DESCRIPTION("RMX2072 MP2650 inherited-state observer without charger writes");
MODULE_LICENSE("GPL");
