"""Chat UI components."""
import reflex as rx
from sanya.state import State


def message_bubble(msg: dict) -> rx.Component:
    is_user = msg["role"] == "user"
    return rx.box(
        rx.text(msg["content"], white_space="pre-wrap"),
        align_self="flex-end" if is_user else "flex-start",
        background=rx.cond(is_user, "blue.500", "gray.100"),
        color=rx.cond(is_user, "white", "gray.800"),
        border_radius="lg",
        padding="3",
        max_width="75%",
        margin_y="1",
    )


def chat_window() -> rx.Component:
    return rx.vstack(
        rx.foreach(State.messages, message_bubble),
        rx.cond(State.is_loading, rx.spinner(size="2")),
        width="100%",
        flex="1",
        overflow_y="auto",
        padding="4",
        align_items="stretch",
    )


def chat_input() -> rx.Component:
    return rx.form(
        rx.hstack(
            rx.input(
                name="message",
                placeholder="Type your message...",
                flex="1",
                disabled=State.is_loading,
            ),
            rx.button(
                "Send",
                type="submit",
                loading=State.is_loading,
            ),
        ),
        on_submit=State.send_message,
        width="100%",
        padding="4",
    )
