# cronspeak - Cron Expression Translator

Bidirectional translation between human schedules and cron expressions.

## Installation

```bash
pip install cronspeak
```

## Quick Reference

| Command | Purpose |
|---------|---------|
| `cronspeak to-cron "TEXT"` | Human → cron expression |
| `cronspeak explain "EXPR"` | Cron → human explanation |
| `cronspeak next "EXPR"` | Show next N run times |
| `cronspeak interactive` | Interactive REPL mode |

## Common Patterns

### Human to Cron

```bash
# Minutes
cronspeak to-cron "every minute"        # * * * * *
cronspeak to-cron "every 5 minutes"     # */5 * * * *
cronspeak to-cron "every 15 minutes"    # */15 * * * *

# Hours
cronspeak to-cron "every hour"          # 0 * * * *
cronspeak to-cron "every 2 hours"       # 0 */2 * * *

# Daily
cronspeak to-cron "every day at 3pm"    # 0 15 * * *
cronspeak to-cron "at 9:30am"           # 30 9 * * *
cronspeak to-cron "noon"                # 0 12 * * *
cronspeak to-cron "midnight"            # 0 0 * * *

# Weekly
cronspeak to-cron "every monday at 9am"     # 0 9 * * 1
cronspeak to-cron "every friday at 5pm"     # 0 17 * * 5
cronspeak to-cron "every weekday at 8am"    # 0 8 * * 1-5
cronspeak to-cron "every weekend at 10am"   # 0 10 * * 0,6

# Monthly
cronspeak to-cron "every month"                     # 0 0 1 * *
cronspeak to-cron "every month on the 15th at 9am"  # 0 9 15 * *
```

### Cron to Human

```bash
cronspeak explain "* * * * *"       # Every minute
cronspeak explain "*/5 * * * *"     # Every 5 minutes
cronspeak explain "0 * * * *"       # Every hour
cronspeak explain "0 15 * * *"      # Every day at 3:00 PM
cronspeak explain "0 9 * * 1"       # Every Monday at 9:00 AM
cronspeak explain "30 8 * * 1-5"    # Every weekday at 8:30 AM
cronspeak explain "0 0 1 * *"       # On the 1st of every month at 12:00 AM
```

### Next Run Times

```bash
# Default: next 5 runs
cronspeak next "*/15 * * * *"

# Custom count
cronspeak next "0 9 * * 1" --count 10

# From specific time
cronspeak next "0 0 1 * *" --from "2024-06-01T00:00:00"
```

## JSON Output

All commands support `--json` for structured output:

```bash
# to-cron with next runs
cronspeak to-cron "every tuesday at 3pm" --json --show-next 3
```

```json
{
  "input": "every tuesday at 3pm",
  "cron": "0 15 * * 2",
  "explanation": "Every Tuesday at 3:00 PM",
  "next_runs": [
    "2026-02-03T15:00:00",
    "2026-02-10T15:00:00",
    "2026-02-17T15:00:00"
  ]
}
```

```bash
# explain
cronspeak explain "30 8 * * 1-5" --json --show-next 3
```

```json
{
  "cron": "30 8 * * 1-5",
  "explanation": "Every weekday at 8:30 AM",
  "next_runs": [
    "2026-02-03T08:30:00",
    "2026-02-04T08:30:00",
    "2026-02-05T08:30:00"
  ]
}
```

```bash
# next
cronspeak next "*/15 * * * *" --json --count 3
```

```json
{
  "cron": "*/15 * * * *",
  "explanation": "Every 15 minutes",
  "from": "2026-02-03T00:05:00",
  "next_runs": [
    "2026-02-03T00:15:00",
    "2026-02-03T00:30:00",
    "2026-02-03T00:45:00"
  ]
}
```

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Parse error or invalid input |

## Python API

```python
from cronspeak import parse_human, explain_cron, get_next_runs

# Human → Cron
expr = parse_human("every day at 3pm")  # "0 15 * * *"

# Cron → Human  
text = explain_cron("0 15 * * *")  # "Every day at 3:00 PM"

# Next runs
from datetime import datetime
runs = get_next_runs("*/5 * * * *", count=3)
# Returns list of datetime objects
```

## Error Handling

Invalid input returns error in JSON mode:

```bash
cronspeak to-cron "invalid schedule" --json
```

```json
{"error": "Could not parse: 'invalid schedule'. Try formats like 'every 5 minutes', 'every day at 3pm', 'every monday at 9am'"}
```

## Cron Field Reference

```
┌───────────── minute (0-59)
│ ┌───────────── hour (0-23)
│ │ ┌───────────── day of month (1-31)
│ │ │ ┌───────────── month (1-12)
│ │ │ │ ┌───────────── day of week (0-6, Sunday=0)
│ │ │ │ │
* * * * *
```

Special characters:
- `*` = any value
- `*/N` = every N units
- `N-M` = range from N to M
- `N,M` = N and M
