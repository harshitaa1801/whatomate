def get_group_msg_sql(group_id, session_id,user_id,limit=100):
    sql = f"""
        SELECT 
            waw.id, waw.msg_id, waw.from_user, waw.to_user, waw.author, waw.author_name, 
            waw.body, waw.message_type, waw.timestamp, waw.has_media, waw.media_base64, 
            waw.from_me, waw.has_quoted_msg, waw.quoted_msg_id, waw.quoted_msg, waw.quoted_participant,
            MAX(wp.author_name) AS quoted_participant_name,
            MAX(wpr.timestamp) AS quoted_msg_reply_time,
            waw.vcards, waw.is_gif,
            COALESCE(twa.user_type, 'user') AS user_type
        FROM 
            whatsapp_message waw 
        LEFT JOIN 
            whatsapp_message wp ON waw.quoted_participant = wp.author
        LEFT JOIN 
            whatsapp_message wpr ON waw.msg_id = wpr.msg_id
        LEFT JOIN 
            ticket_service_whatsappagents twa ON waw.author = twa.agent_number AND twa.user_id = '{user_id}'
        WHERE 
            waw.group_id = '{group_id}' AND waw.session_id = '{session_id}'
        GROUP BY 
            waw.id, waw.msg_id, waw.from_user, waw.to_user, waw.author, waw.author_name, 
            waw.body, waw.message_type, waw.timestamp, waw.has_media, waw.media_base64, 
            waw.from_me, waw.has_quoted_msg, waw.quoted_msg_id, waw.quoted_msg, waw.quoted_participant,
            waw.vcards, waw.is_gif, twa.user_type
        ORDER BY
            waw.timestamp DESC limit {limit};
    """
    return sql


def get_group_msg_prev_sql(group_id, session_id,user_id,msg_id,limit=100):
    sql = f"""
        SELECT 
            waw.id, waw.msg_id, waw.from_user, waw.to_user, waw.author, waw.author_name, 
            waw.body, waw.message_type, waw.timestamp, waw.has_media, waw.media_base64, 
            waw.from_me, waw.has_quoted_msg, waw.quoted_msg_id, waw.quoted_msg, waw.quoted_participant,
            MAX(wp.author_name) AS quoted_participant_name,
            MAX(wpr.timestamp) AS quoted_msg_reply_time,
            waw.vcards, waw.is_gif,
            COALESCE(twa.user_type, 'user') AS user_type
        FROM 
            whatsapp_message waw 
        LEFT JOIN 
            whatsapp_message wp ON waw.quoted_participant = wp.author
        LEFT JOIN 
            whatsapp_message wpr ON waw.msg_id = wpr.msg_id
        LEFT JOIN 
            ticket_service_whatsappagents twa ON waw.author = twa.agent_number AND twa.user_id = '{user_id}'
        WHERE 
            waw.group_id = '{group_id}' AND waw.session_id = '{session_id}' AND waw.msg_id < '{msg_id}'
        GROUP BY 
            waw.id, waw.msg_id, waw.from_user, waw.to_user, waw.author, waw.author_name, 
            waw.body, waw.message_type, waw.timestamp, waw.has_media, waw.media_base64, 
            waw.from_me, waw.has_quoted_msg, waw.quoted_msg_id, waw.quoted_msg, waw.quoted_participant,
            waw.vcards, waw.is_gif, twa.user_type
        ORDER BY
            waw.timestamp DESC limit {limit};
    """
    return sql

def get_group_msg_next_sql(group_id, session_id,user_id,msg_id,limit=100):
    sql = f"""
        SELECT 
            waw.id, waw.msg_id, waw.from_user, waw.to_user, waw.author, waw.author_name, 
            waw.body, waw.message_type, waw.timestamp, waw.has_media, waw.media_base64, 
            waw.from_me, waw.has_quoted_msg, waw.quoted_msg_id, waw.quoted_msg, waw.quoted_participant,
            MAX(wp.author_name) AS quoted_participant_name,
            MAX(wpr.timestamp) AS quoted_msg_reply_time,
            waw.vcards, waw.is_gif,
            COALESCE(twa.user_type, 'user') AS user_type
        FROM 
            whatsapp_message waw 
        LEFT JOIN 
            whatsapp_message wp ON waw.quoted_participant = wp.author
        LEFT JOIN 
            whatsapp_message wpr ON waw.msg_id = wpr.msg_id
        LEFT JOIN 
            ticket_service_whatsappagents twa ON waw.author = twa.agent_number AND twa.user_id = '{user_id}'
        WHERE 
            waw.group_id = '{group_id}' AND waw.session_id = '{session_id}' AND waw.msg_id > '{msg_id}'
        GROUP BY 
            waw.id, waw.msg_id, waw.from_user, waw.to_user, waw.author, waw.author_name, 
            waw.body, waw.message_type, waw.timestamp, waw.has_media, waw.media_base64, 
            waw.from_me, waw.has_quoted_msg, waw.quoted_msg_id, waw.quoted_msg, waw.quoted_participant,
            waw.vcards, waw.is_gif, twa.user_type
        ORDER BY
            waw.timestamp DESC limit {limit};
    """
    return sql
