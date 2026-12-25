def consume(bot, energy_wh, capacity_wh):
    used = max(0.0, energy_wh)
    bot.energy += used
    bot.battery_wh = max(0.0, bot.battery_wh - used)
    bot.battery = int(100 * bot.battery_wh / capacity_wh)


def charge_rate(battery_wh, capacity_wh, model):
    percent = 100 * battery_wh / capacity_wh
    maximum = model["max_charge_rate_wh_s"]
    threshold = model["cv_start_pct"]
    if percent <= threshold:
        return maximum
    taper = max(0.08, (100 - percent) / (100 - threshold))
    return maximum * taper
