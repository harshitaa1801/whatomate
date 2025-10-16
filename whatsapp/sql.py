def get_group_msg_sql(group_id, session_id, user_id, cursor=None, direction="prev", limit=100):
    """
    Unified pagination query for group messages.

    Args:
        group_id: Group identifier
        session_id: Session identifier
        user_id: User identifier
        cursor: Message ID to paginate from (None for latest messages)
        direction: "prev" for older messages, "next" for newer messages
        limit: Number of messages to return

    Returns:
        SQL query string
    """

    # Build WHERE clause
    where_conditions = [
        f"waw.group_id = '{group_id}'",
        f"waw.session_id = '{session_id}'"
    ]

    if cursor:
        if direction == "prev":
            where_conditions.append(f"waw.msg_id < '{cursor}'")
        elif direction == "next":
            where_conditions.append(f"waw.msg_id > '{cursor}'")

    where_clause = " AND ".join(where_conditions)

    sql = f"""
        SELECT
            waw.id,
            waw.msg_id,
            waw.from_user,
            waw.to_user,
            waw.author,
            waw.author_name,
            waw.body,
            waw.message_type,
            waw.timestamp,
            waw.has_media,
            waw.media_base64,
            waw.media_path,
            waw.from_me,
            waw.has_quoted_msg,
            wp.id as quoted_msg_id,
            waw.quoted_msg,
            wp.author as quoted_participant,
            wp.author_name AS quoted_participant_name,
            waw.vcards,
            waw.is_gif,
            waw.status
        FROM
            whatsapp_message AS waw
        LEFT JOIN
            whatsapp_message AS wp
            ON waw.quoted_msg_id = wp.msg_id AND waw.session_id = wp.session_id
        WHERE
            {where_clause}
        ORDER BY
            waw.timestamp DESC
        LIMIT {limit};
    """
    return sql
