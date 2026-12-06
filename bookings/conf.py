import datetime
from decimal import Decimal

# Provisioned maintenance interval between consecutive events (in minutes)
MAINTENANCE_BUFFER_MINUTES = 120

# Standard provisioned time slots for morning and evening events
# Format: (start_time, end_time)
PROVISIONAL_SLOT_TIMINGS = {
    'morning': (datetime.time(8, 0), datetime.time(14, 0)),    # 08:00 to 14:00 (6 hours)
    'evening': (datetime.time(16, 0), datetime.time(23, 0)),   # 16:00 to 23:00 (7 hours)
    'full_day': (datetime.time(6, 0), datetime.time(23, 59)),  # 06:00 to 23:59 (Entire day)
}

# Default start time for morning and evening slots when setting time
DEFAULT_SLOT_START_TIMES = {
    'morning': datetime.time(8, 0),
    'evening': datetime.time(16, 0),
    'full_day': datetime.time(6, 0),
}

