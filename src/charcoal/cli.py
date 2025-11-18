"""CLI entry point for Charcoal."""

import typer

app = typer.Typer(
    name="charcoal",
    help="Charcoal - Git workflow tool",
)


@app.callback(invoke_without_command=True)
def callback(
    ctx: typer.Context,
    version: bool = typer.Option(None, "--version", "-v", help="Show version"),
):
    """Charcoal - Git workflow tool."""
    if version:
        from charcoal import __version__
        typer.echo(f"Charcoal version {__version__}")
        raise typer.Exit()

    # If no subcommand, show help
    if ctx.invoked_subcommand is None:
        typer.echo(ctx.get_help())
        raise typer.Exit()


def main():
    """Main CLI entry point."""
    app()


if __name__ == "__main__":
    main()
