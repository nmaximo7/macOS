from datetime import date

from litcal_roman import CalendarConfig, get_liturgical_day

today = date.today()
liturgical_day = get_liturgical_day(today, CalendarConfig.us())

print(today)
print(liturgical_day.celebration.name)
