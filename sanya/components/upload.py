"""File upload component."""
import reflex as rx
from sanya.state import State


def upload_zone() -> rx.Component:
    return rx.vstack(
        rx.upload(
            rx.vstack(
                rx.icon("upload", size=24),
                rx.text("Drop a PDF or image here, or click to browse", color="gray.500"),
                align="center",
                padding="6",
            ),
            id="contract-upload",
            accept={
                "application/pdf": [".pdf"],
                "image/*": [".jpg", ".jpeg", ".png", ".webp"],
            },
            max_files=1,
            border="2px dashed",
            border_color="gray.300",
            border_radius="md",
            cursor="pointer",
        ),
        rx.button(
            "Analyze Document",
            on_click=State.handle_upload(rx.upload_files(upload_id="contract-upload")),
            loading=State.is_loading,
            variant="outline",
            size="2",
        ),
        rx.cond(
            State.upload_status != "",
            rx.text(State.upload_status, color="blue.500", font_size="sm"),
        ),
        width="100%",
        padding_x="4",
        padding_bottom="2",
    )
