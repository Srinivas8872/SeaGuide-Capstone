from collections import defaultdict


class ConversationMemoryStore:
    """In-memory per-user conversation history isolated by (user_id, session_id)."""

    def __init__(self, max_turns: int = 10) -> None:
        self.max_turns = max_turns
        self._store: dict[tuple[int, str], list[dict[str, str]]] = defaultdict(list)

    def get_history(self, user_id: int, session_id: str) -> list[dict[str, str]]:
        return list(self._store[(user_id, session_id)])

    def append_turn(self, user_id: int, session_id: str, user_msg: str, assistant_msg: str) -> None:
        key = (user_id, session_id)
        self._store[key].append({"role": "user", "content": user_msg})
        self._store[key].append({"role": "assistant", "content": assistant_msg})
        max_items = self.max_turns * 2
        if len(self._store[key]) > max_items:
            self._store[key] = self._store[key][-max_items:]

    def clear(self, user_id: int, session_id: str) -> None:
        self._store.pop((user_id, session_id), None)


memory_store = ConversationMemoryStore()
