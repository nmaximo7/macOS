from datetime import date
from litcal_roman import get_liturgical_day, CalendarConfig

today = date.today()
liturgical_day = get_liturgical_day(today, CalendarConfig.us())

print(today)
print(liturgical_day.celebration.name)
