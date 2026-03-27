from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional

import typer
from typing import Annotated


class OutputFormat(str, Enum):
    TEXT = "text"
    JSON = "json"
    SARIF = "sarif"


@dataclass
class ScanOptions:
    concurrency: int = 3
    format: OutputFormat = OutputFormat.TEXT
    output: Optional[Path] = None
    skip_existing: bool = False


app = typer.Typer(
    name="ghbom",
    help="Scan GitHub organization repos for compromised GitHub Actions",
)


@app.command()
def main(
    org: Annotated[str, typer.Option("--org", help="GitHub organization to scan")],
    concurrency: Annotated[int, typer.Option("--concurrency", help="Number of repos to scan in parallel")] = 3,
    format: Annotated[OutputFormat, typer.Option("--format", help="Output format")] = OutputFormat.TEXT,
    output: Annotated[Optional[str], typer.Option("--output", help="Output file path")] = None,
    skip_existing: Annotated[bool, typer.Option("--skip-existing", help="Skip repos already scanned")] = False,
):
    from ghbom.scanner import Scanner

    if concurrency < 1 or concurrency > 20:
        raise typer.BadParameter("--concurrency must be between 1 and 20")

    options = ScanOptions(
        concurrency=concurrency,
        format=format,
        output=Path(output) if output else None,
        skip_existing=skip_existing,
    )

    scanner = Scanner()
    result = scanner.scan(org, options)

    from ghbom.output.text_formatter import format_text
    from ghbom.output.json_formatter import format_json
    from ghbom.output.sarif_formatter import format_sarif
    from ghbom.advisory_db import get_advisory_db_version

    if format == OutputFormat.TEXT:
        content = format_text(result)
    elif format == OutputFormat.JSON:
        content = format_json(result)
    else:
        content = format_sarif(result, get_advisory_db_version())

    if options.output:
        options.output.write_text(content)
    else:
        typer.echo(content)

    raise typer.Exit(code=0)
