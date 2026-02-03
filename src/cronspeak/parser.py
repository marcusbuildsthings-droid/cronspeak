"""Core parsing functions for cronspeak."""

import re
from datetime import datetime
from typing import List, Optional, Tuple
from croniter import croniter


def parse_human(text: str) -> str:
    """
    Convert human-readable schedule to cron expression.
    
    Examples:
        "every minute" -> "* * * * *"
        "every 5 minutes" -> "*/5 * * * *"
        "every hour" -> "0 * * * *"
        "every day at 3pm" -> "0 15 * * *"
        "every monday at 9am" -> "0 9 * * 1"
        "every weekday at 8:30am" -> "30 8 * * 1-5"
    """
    text = text.lower().strip()
    
    # Remove common prefixes
    text = re.sub(r'^(run\s+)?', '', text)
    
    # Every minute
    if re.match(r'^every\s+minute$', text):
        return "* * * * *"
    
    # Every N minutes
    match = re.match(r'^every\s+(\d+)\s+minutes?$', text)
    if match:
        return f"*/{match.group(1)} * * * *"
    
    # Every hour
    if re.match(r'^every\s+hour$', text):
        return "0 * * * *"
    
    # Every N hours
    match = re.match(r'^every\s+(\d+)\s+hours?$', text)
    if match:
        return f"0 */{match.group(1)} * * *"
    
    # Every day (at midnight by default)
    if re.match(r'^every\s+day$', text):
        return "0 0 * * *"
    
    # Every day at TIME
    match = re.match(r'^every\s+day\s+at\s+(.+)$', text)
    if match:
        hour, minute = _parse_time(match.group(1))
        return f"{minute} {hour} * * *"
    
    # At TIME (implies daily)
    match = re.match(r'^at\s+(.+)$', text)
    if match:
        hour, minute = _parse_time(match.group(1))
        return f"{minute} {hour} * * *"
    
    # Every week (sunday at midnight by default)
    if re.match(r'^every\s+week$', text):
        return "0 0 * * 0"
    
    # Every WEEKDAY
    match = re.match(r'^every\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)$', text)
    if match:
        dow = _day_to_num(match.group(1))
        return f"0 0 * * {dow}"
    
    # Every WEEKDAY at TIME
    match = re.match(r'^every\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\s+at\s+(.+)$', text)
    if match:
        dow = _day_to_num(match.group(1))
        hour, minute = _parse_time(match.group(2))
        return f"{minute} {hour} * * {dow}"
    
    # Every weekday (mon-fri)
    if re.match(r'^every\s+weekday$', text):
        return "0 0 * * 1-5"
    
    # Every weekday at TIME
    match = re.match(r'^every\s+weekday\s+at\s+(.+)$', text)
    if match:
        hour, minute = _parse_time(match.group(1))
        return f"{minute} {hour} * * 1-5"
    
    # Every weekend
    if re.match(r'^every\s+weekend$', text):
        return "0 0 * * 0,6"
    
    # Every weekend at TIME
    match = re.match(r'^every\s+weekend\s+at\s+(.+)$', text)
    if match:
        hour, minute = _parse_time(match.group(1))
        return f"{minute} {hour} * * 0,6"
    
    # Every month (1st at midnight)
    if re.match(r'^every\s+month$', text):
        return "0 0 1 * *"
    
    # Every month on the Nth
    match = re.match(r'^every\s+month\s+on\s+the\s+(\d+)(?:st|nd|rd|th)?$', text)
    if match:
        return f"0 0 {match.group(1)} * *"
    
    # Every month on the Nth at TIME
    match = re.match(r'^every\s+month\s+on\s+the\s+(\d+)(?:st|nd|rd|th)?\s+at\s+(.+)$', text)
    if match:
        hour, minute = _parse_time(match.group(2))
        return f"{minute} {hour} {match.group(1)} * *"
    
    # Every year (jan 1 at midnight)
    if re.match(r'^every\s+year$', text):
        return "0 0 1 1 *"
    
    # Noon / midnight shortcuts
    if text in ['noon', 'at noon', 'every day at noon']:
        return "0 12 * * *"
    if text in ['midnight', 'at midnight', 'every day at midnight']:
        return "0 0 * * *"
    
    raise ValueError(f"Could not parse: '{text}'. Try formats like 'every 5 minutes', 'every day at 3pm', 'every monday at 9am'")


def explain_cron(expr: str) -> str:
    """
    Convert cron expression to human-readable explanation.
    
    Examples:
        "* * * * *" -> "Every minute"
        "0 15 * * *" -> "Every day at 3:00 PM"
        "0 9 * * 1" -> "Every Monday at 9:00 AM"
    """
    parts = expr.strip().split()
    if len(parts) != 5:
        raise ValueError(f"Invalid cron expression: expected 5 fields, got {len(parts)}")
    
    minute, hour, dom, month, dow = parts
    
    # Simple cases first
    if expr == "* * * * *":
        return "Every minute"
    
    if minute.startswith("*/") and hour == "*" and dom == "*" and month == "*" and dow == "*":
        n = minute[2:]
        return f"Every {n} minutes" if n != "1" else "Every minute"
    
    if minute == "0" and hour.startswith("*/") and dom == "*" and month == "*" and dow == "*":
        n = hour[2:]
        return f"Every {n} hours" if n != "1" else "Every hour"
    
    if minute == "0" and hour == "*" and dom == "*" and month == "*" and dow == "*":
        return "Every hour"
    
    # Build description for specific times
    time_str = _format_time(hour, minute)
    
    # Every day at TIME
    if dom == "*" and month == "*" and dow == "*":
        if minute == "0" and hour == "0":
            return "Every day at midnight"
        if minute == "0" and hour == "12":
            return "Every day at noon"
        return f"Every day at {time_str}"
    
    # Specific day of week
    if dom == "*" and month == "*" and dow != "*":
        dow_str = _explain_dow(dow)
        if minute == "0" and hour == "0":
            return f"Every {dow_str} at midnight"
        return f"Every {dow_str} at {time_str}"
    
    # Specific day of month
    if dom != "*" and month == "*" and dow == "*":
        dom_str = _ordinal(int(dom))
        return f"On the {dom_str} of every month at {time_str}"
    
    # Specific month and day
    if dom != "*" and month != "*" and dow == "*":
        month_str = _month_name(int(month))
        dom_str = _ordinal(int(dom))
        return f"On {month_str} {dom_str} at {time_str}"
    
    # Fallback: describe each field
    return _describe_all_fields(minute, hour, dom, month, dow)


def get_next_runs(expr: str, count: int = 5, base_time: Optional[datetime] = None) -> List[datetime]:
    """Get the next N run times for a cron expression."""
    if base_time is None:
        base_time = datetime.now()
    
    cron = croniter(expr, base_time)
    return [cron.get_next(datetime) for _ in range(count)]


def _parse_time(time_str: str) -> Tuple[int, int]:
    """Parse time string like '3pm', '15:30', '9:00am' into (hour, minute)."""
    time_str = time_str.strip().lower()
    
    # Handle 12-hour format with am/pm
    match = re.match(r'^(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$', time_str)
    if match:
        hour = int(match.group(1))
        minute = int(match.group(2)) if match.group(2) else 0
        ampm = match.group(3)
        
        if ampm == 'pm' and hour != 12:
            hour += 12
        elif ampm == 'am' and hour == 12:
            hour = 0
        
        return hour, minute
    
    raise ValueError(f"Could not parse time: '{time_str}'")


def _day_to_num(day: str) -> int:
    """Convert day name to cron number (0=Sunday)."""
    days = {
        'sunday': 0, 'sun': 0,
        'monday': 1, 'mon': 1,
        'tuesday': 2, 'tue': 2,
        'wednesday': 3, 'wed': 3,
        'thursday': 4, 'thu': 4,
        'friday': 5, 'fri': 5,
        'saturday': 6, 'sat': 6,
    }
    return days.get(day.lower(), -1)


def _num_to_day(num: int) -> str:
    """Convert cron day number to name."""
    days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
    return days[num % 7]


def _format_time(hour: str, minute: str) -> str:
    """Format hour and minute into human-readable time."""
    if hour == "*" or minute == "*":
        return f"{hour}:{minute}"
    
    h = int(hour)
    m = int(minute)
    
    ampm = "AM" if h < 12 else "PM"
    h_12 = h % 12
    if h_12 == 0:
        h_12 = 12
    
    if m == 0:
        return f"{h_12}:00 {ampm}"
    return f"{h_12}:{m:02d} {ampm}"


def _explain_dow(dow: str) -> str:
    """Explain day of week field."""
    if dow == "*":
        return "day"
    if dow == "1-5":
        return "weekday"
    if dow in ("0,6", "6,0"):
        return "weekend day"
    if dow.isdigit():
        return _num_to_day(int(dow))
    if "," in dow:
        days = [_num_to_day(int(d)) for d in dow.split(",")]
        return " and ".join(days)
    if "-" in dow:
        start, end = dow.split("-")
        return f"{_num_to_day(int(start))} through {_num_to_day(int(end))}"
    return dow


def _ordinal(n: int) -> str:
    """Convert number to ordinal (1 -> 1st, 2 -> 2nd, etc.)."""
    if 11 <= n <= 13:
        return f"{n}th"
    suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')
    return f"{n}{suffix}"


def _month_name(n: int) -> str:
    """Convert month number to name."""
    months = ['', 'January', 'February', 'March', 'April', 'May', 'June',
              'July', 'August', 'September', 'October', 'November', 'December']
    return months[n] if 1 <= n <= 12 else str(n)


def _describe_all_fields(minute: str, hour: str, dom: str, month: str, dow: str) -> str:
    """Fallback: describe all cron fields."""
    parts = []
    
    if minute == "*":
        parts.append("every minute")
    elif minute.startswith("*/"):
        parts.append(f"every {minute[2:]} minutes")
    else:
        parts.append(f"at minute {minute}")
    
    if hour != "*":
        if hour.startswith("*/"):
            parts.append(f"every {hour[2:]} hours")
        else:
            parts.append(f"at hour {hour}")
    
    if dom != "*":
        parts.append(f"on day {dom}")
    
    if month != "*":
        parts.append(f"in month {month}")
    
    if dow != "*":
        parts.append(f"on {_explain_dow(dow)}")
    
    return ", ".join(parts).capitalize()
