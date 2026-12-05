from stackscout.config import MAX_EXTERNAL_DESCRIPTION_CHARS


def truncate_description(value: str | None) -> str | None:
    return value[:MAX_EXTERNAL_DESCRIPTION_CHARS] if value is not None else None
