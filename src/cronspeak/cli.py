"""Command-line interface for cronspeak."""

import json
import sys
from datetime import datetime

import click

from . import __version__
from .parser import parse_human, explain_cron, get_next_runs


@click.group()
@click.version_option(__version__, prog_name="cronspeak")
def main():
    """Translate between human-readable schedules and cron expressions.
    
    \b
    Examples:
      cronspeak to-cron "every 5 minutes"
      cronspeak explain "0 15 * * 1"
      cronspeak next "*/10 * * * *"
    """
    pass


@main.command("to-cron")
@click.argument("text")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
@click.option("--show-next", "-n", default=0, help="Show N next run times")
def to_cron(text: str, as_json: bool, show_next: int):
    """Convert human-readable schedule to cron expression.
    
    \b
    Examples:
      cronspeak to-cron "every 5 minutes"
      cronspeak to-cron "every day at 3pm"
      cronspeak to-cron "every monday at 9am"
      cronspeak to-cron "every weekday at 8:30am"
    """
    try:
        expr = parse_human(text)
        
        if as_json:
            result = {
                "input": text,
                "cron": expr,
                "explanation": explain_cron(expr),
            }
            if show_next > 0:
                runs = get_next_runs(expr, show_next)
                result["next_runs"] = [r.isoformat() for r in runs]
            click.echo(json.dumps(result, indent=2))
        else:
            click.echo(expr)
            if show_next > 0:
                click.echo(f"\nNext {show_next} runs:")
                for run in get_next_runs(expr, show_next):
                    click.echo(f"  {run.strftime('%Y-%m-%d %H:%M:%S')}")
    except ValueError as e:
        if as_json:
            click.echo(json.dumps({"error": str(e)}), err=True)
        else:
            click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@main.command("explain")
@click.argument("expression")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
@click.option("--show-next", "-n", default=0, help="Show N next run times")
def explain(expression: str, as_json: bool, show_next: int):
    """Explain a cron expression in plain English.
    
    \b
    Examples:
      cronspeak explain "* * * * *"
      cronspeak explain "0 15 * * 1"
      cronspeak explain "30 8 * * 1-5" --show-next 5
    """
    try:
        explanation = explain_cron(expression)
        
        if as_json:
            result = {
                "cron": expression,
                "explanation": explanation,
            }
            if show_next > 0:
                runs = get_next_runs(expression, show_next)
                result["next_runs"] = [r.isoformat() for r in runs]
            click.echo(json.dumps(result, indent=2))
        else:
            click.echo(explanation)
            if show_next > 0:
                click.echo(f"\nNext {show_next} runs:")
                for run in get_next_runs(expression, show_next):
                    click.echo(f"  {run.strftime('%Y-%m-%d %H:%M:%S')}")
    except ValueError as e:
        if as_json:
            click.echo(json.dumps({"error": str(e)}), err=True)
        else:
            click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@main.command("next")
@click.argument("expression")
@click.option("--count", "-n", default=5, help="Number of runs to show")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
@click.option("--from", "from_time", default=None, help="Base time (ISO format)")
def next_runs(expression: str, count: int, as_json: bool, from_time: str):
    """Show the next N run times for a cron expression.
    
    \b
    Examples:
      cronspeak next "*/15 * * * *"
      cronspeak next "0 9 * * 1" --count 10
      cronspeak next "0 0 1 * *" --from "2024-06-01T00:00:00"
    """
    try:
        base = datetime.fromisoformat(from_time) if from_time else datetime.now()
        runs = get_next_runs(expression, count, base)
        
        if as_json:
            result = {
                "cron": expression,
                "explanation": explain_cron(expression),
                "from": base.isoformat(),
                "next_runs": [r.isoformat() for r in runs]
            }
            click.echo(json.dumps(result, indent=2))
        else:
            click.echo(f"Schedule: {explain_cron(expression)}")
            click.echo(f"\nNext {count} runs:")
            for run in runs:
                click.echo(f"  {run.strftime('%Y-%m-%d %H:%M:%S (%A)')}")
    except ValueError as e:
        if as_json:
            click.echo(json.dumps({"error": str(e)}), err=True)
        else:
            click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@main.command("interactive")
def interactive():
    """Interactive mode: enter schedules or cron expressions.
    
    Enter a human-readable schedule or a cron expression.
    The tool will detect which one and translate accordingly.
    Type 'quit' or 'exit' to leave.
    """
    click.echo("Cronspeak interactive mode")
    click.echo("Enter a schedule ('every 5 minutes') or cron expression ('*/5 * * * *')")
    click.echo("Type 'quit' to exit\n")
    
    while True:
        try:
            text = click.prompt("", prompt_suffix="> ")
        except click.Abort:
            break
        
        if text.lower() in ('quit', 'exit', 'q'):
            break
        
        if not text.strip():
            continue
        
        # Detect if it's a cron expression (5 space-separated fields)
        parts = text.strip().split()
        if len(parts) == 5 and all(_is_cron_field(p) for p in parts):
            # It's a cron expression
            try:
                explanation = explain_cron(text)
                runs = get_next_runs(text, 3)
                click.echo(f"  → {explanation}")
                click.echo(f"  Next: {runs[0].strftime('%Y-%m-%d %H:%M')}")
            except ValueError as e:
                click.echo(f"  Error: {e}")
        else:
            # It's human text
            try:
                expr = parse_human(text)
                runs = get_next_runs(expr, 3)
                click.echo(f"  → {expr}")
                click.echo(f"  Next: {runs[0].strftime('%Y-%m-%d %H:%M')}")
            except ValueError as e:
                click.echo(f"  Error: {e}")
        
        click.echo()


def _is_cron_field(s: str) -> bool:
    """Check if string looks like a cron field."""
    # Cron fields contain: digits, *, /, -, ,
    import re
    return bool(re.match(r'^[\d\*\/\-\,]+$', s))


if __name__ == "__main__":
    main()
