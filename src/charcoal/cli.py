"""Charcoal CLI entry point."""

import typer

app = typer.Typer()


@app.command()
def main():
    """Charcoal CLI application."""
    typer.echo("Charcoal CLI")


if __name__ == "__main__":
    app()
