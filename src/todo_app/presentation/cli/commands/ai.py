from uuid import UUID

import typer

from todo_app.contexts.ai.application.dto.suggestion_dto import GenerateSuggestionInput
from todo_app.presentation.cli.runtime import container, run

app = typer.Typer(help="AI suggestion commands.")


@app.command("generate-suggestion")
def generate_suggestion(
    owner: UUID = typer.Option(..., help="Owner user id"),
    instruction: str = typer.Option(
        "Suggest the next task I should focus on.", help="Instruction for the model"
    ),
) -> None:
    command = container().ai.generate_suggestion_command()
    result = run(
        lambda: command.execute(GenerateSuggestionInput(owner_id=owner, instruction=instruction))
    )
    typer.echo(f"[{result.status}] {result.response}")
