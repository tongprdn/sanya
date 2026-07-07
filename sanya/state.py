"""Reflex app state — manages session, chat, and contract lifecycle."""
import uuid
import reflex as rx
from sanya.models import Message, Role, ContractData
from sanya.agents import paralegal, drafter
from sanya.services import database, storage, file_processor


class State(rx.State):
    session_id: str = ""
    messages: list[dict] = []       # [{role, content}] for UI rendering
    contract_data: dict = {}
    is_loading: bool = False
    is_complete: bool = False
    document_text: str = ""
    upload_status: str = ""

    def on_load(self):
        if not self.session_id:
            self.session_id = str(uuid.uuid4())
        history = database.get_history(self.session_id)
        self.messages = [{"role": m.role, "content": m.content} for m in history]
        data = database.get_contract_data(self.session_id)
        if data:
            self.contract_data = data.model_dump()
            self.is_complete = data.is_complete()

    @rx.event(background=True)
    async def send_message(self, form_data: dict):
        user_text = form_data.get("message", "").strip()
        if not user_text:
            return

        async with self:
            self.messages.append({"role": "user", "content": user_text})
            self.is_loading = True

        user_msg = Message(role=Role.user, content=user_text)
        database.save_message(self.session_id, user_msg)

        history = database.get_history(self.session_id)
        reply, data = await paralegal.chat(history[:-1], user_text)

        assistant_msg = Message(role=Role.assistant, content=reply)
        database.save_message(self.session_id, assistant_msg)

        async with self:
            # strip the json block from displayed reply
            display_reply = reply.split("```json")[0].strip() if "```json" in reply else reply
            self.messages.append({"role": "assistant", "content": display_reply})
            self.is_loading = False

            if data:
                self.contract_data = data.model_dump()
                database.save_contract_data(self.session_id, data)
                if data.is_complete():
                    self.is_complete = True

    @rx.event(background=True)
    async def generate_document(self):
        async with self:
            self.is_loading = True

        data = ContractData(**self.contract_data)
        template_name = f"{data.contract_type}.txt"
        template = storage.download_template(template_name)
        document = await drafter.draft(template, data)

        async with self:
            self.document_text = document
            self.is_loading = False

    @rx.event(background=True)
    async def handle_upload(self, files: list[rx.UploadFile]):
        if not files:
            return

        file = files[0]
        data = await file.read()
        path = storage.upload_user_file(self.session_id, file.filename, data)

        async with self:
            self.upload_status = f"Processing {file.filename}..."
            self.is_loading = True

        text = file_processor.extract_text(data, file.filename)
        summary_prompt = f"Please review this contract and summarize the key terms and any risks:\n\n{text[:4000]}"

        history = database.get_history(self.session_id)
        reply, _ = await paralegal.chat(history, summary_prompt)

        storage.delete_user_file(path)

        async with self:
            self.messages.append({"role": "assistant", "content": reply})
            self.upload_status = ""
            self.is_loading = False
