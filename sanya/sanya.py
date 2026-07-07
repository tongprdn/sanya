"""Main app — pages and routing."""
import reflex as rx
from sanya.state import State
from sanya.components.chat import chat_window, chat_input
from sanya.components.upload import upload_zone


def index() -> rx.Component:
    return rx.vstack(
        # Header
        rx.hstack(
            rx.heading("Sanya AI", size="6"),
            rx.text("Thai Legal Assistant", color="gray.500"),
            align="center",
            padding="4",
            border_bottom="1px solid",
            border_color="gray.200",
            width="100%",
        ),

        # Chat area
        chat_window(),

        # Upload zone
        upload_zone(),

        # Document ready banner
        rx.cond(
            State.is_complete,
            rx.vstack(
                rx.callout(
                    "All information collected. Ready to generate your contract.",
                    icon="check",
                    color_scheme="green",
                ),
                rx.button(
                    "Generate Contract",
                    on_click=State.generate_document,
                    loading=State.is_loading,
                    color_scheme="green",
                    size="3",
                ),
                rx.cond(
                    State.document_text != "",
                    rx.vstack(
                        rx.text_area(
                            value=State.document_text,
                            read_only=True,
                            height="300px",
                            width="100%",
                        ),
                        rx.button(
                            "Download .txt",
                            on_click=rx.download(
                                data=State.document_text,
                                filename="contract.txt",
                            ),
                            variant="outline",
                        ),
                        width="100%",
                        padding_x="4",
                    ),
                ),
                width="100%",
                padding="4",
                gap="3",
            ),
        ),

        # Input
        chat_input(),

        height="100vh",
        width="100%",
        max_width="800px",
        margin="0 auto",
        overflow="hidden",
        on_mount=State.on_load,
    )


app = rx.App(
    theme=rx.theme(appearance="light", accent_color="blue"),
)
app.add_page(index, route="/", title="Sanya AI")
