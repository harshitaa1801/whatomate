# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Django REST Framework backend for a WhatsApp Hub application that integrates with WhatsApp Web API to manage WhatsApp sessions, sync messages, and provide a chat viewer interface. The system uses Docker for containerization, PostgreSQL for data persistence, Redis for Celery task queuing, and AWS S3 for media storage.

## Architecture

### Core Components

1. **WhatsApp Integration Layer** (`whatsapp/wa_gateway_utils.py`)
   - `WhatsappGatewayHelper`: Centralized client for all WhatsApp Gateway API interactions
   - Handles session management, message sending/receiving, media downloads, group operations
   - The gateway runs as a separate containerized service (`whatsapp_api`) using `chrishubert/whatsapp-web-api` image

2. **Message Processing Pipeline**
   - Webhook receiver (`whatsapp/views.py::webhook`) receives real-time messages from WhatsApp Gateway
   - `MessageParser` (`whatsapp/whatsapp_helper.py`) handles parsing of both real-time (`parse_message_create`) and historical messages (`parse_message_old_data`)
   - Media files are automatically uploaded to S3 with OGG audio conversion to MP3 using ffmpeg
   - Messages are saved with conversation context, supporting both groups and individual chats

3. **Session Management**
   - Each user can have up to 2 active WhatsApp sessions (enforced in `startSession` view)
   - Sessions track connection status via `Session_Status` model with webhook-driven updates
   - QR code authentication flow: start session → generate QR → poll status → mark active

4. **Background Tasks** (Celery)
   - `sync_chats` task: Bulk syncs all chats and historical messages for a session
   - Uses bulk operations with conversation pre-creation for performance
   - Implements batching (100 messages) and fault tolerance with individual fallback on batch failures

5. **Media Handling**
   - S3 bucket: `gh-private-contents` (region: `ap-south-1`)
   - Presigned URLs (default 6-minute expiry) for secure media access
   - Two-tier system: stores media_base64 initially, lazy-loads to S3 on first access via `get_media` API
   - Media organized by path: `whatsapp_hub_media/{session_id}/{chat_id}-{timestamp}.{ext}`

## Common Development Commands

### Local Development (Docker)
```bash
# Start all services
docker-compose -f docker-compose-dev.yml up -d

# View logs
docker-compose -f docker-compose-dev.yml logs -f backend
docker-compose -f docker-compose-dev.yml logs -f celery

# Stop services
docker-compose -f docker-compose-dev.yml down
```

### Production Deployment
```bash
# Start production services
docker-compose -f docker-compose-prod.yml up -d
```

### Database Migrations
```bash
# Inside container (migrations run automatically via docker-entrypoint.sh)
python manage.py makemigrations
python manage.py migrate

# Create migrations for specific app
python manage.py makemigrations whatsapp
```

### Django Management
```bash
# Create superuser
python manage.py createsuperuser

# Django shell
python manage.py shell

# Collect static files
python manage.py collectstatic --noinput
```

### Celery Operations
```bash
# Start Celery worker (already runs in docker-compose)
celery -A whatsapp_chat_viewer_backend worker --loglevel=info

# Monitor Celery tasks
# Use Flower or check Redis directly
```

## Key Configuration

### Environment Variables (Required)
- Database: `DB_NAME`, `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`
- S3: `S3_TMP_BUCKET_REGION`, `S3_TMP_BUCKET_NAME`, `S3_TMP_BUCKET_ACCESS_KEY`, `S3_TMP_BUCKET_SECRET_KEY`
- WhatsApp Gateway: `WHATSAPP_API_BASE_URL`, `WHATSAPP_API_KEY`, `WHATSAPP_MSG_SYNC_LIMIT`
- Celery: `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` (defaults to Redis at localhost:6379)

### Docker Services
- `backend`: Django app on port 8000
- `database`: PostgreSQL 16.1 on port 5432
- `whatsapp_api`: WhatsApp Web API gateway on port 3000 (sends webhooks to `http://backend:8000/api/webhook/`)
- `redis`: Redis Alpine on port 6379
- `celery`: Celery worker for background tasks

### API Structure
- `/admin/`: Django admin
- `/users/`: User authentication (JWT-based with SimpleJWT)
- `/api/`: WhatsApp operations (sessions, chats, messages)
- `/healthcheck/`: Service health endpoints

## Important Implementation Notes

1. **Message Deduplication**: Messages use `msg_id` as the unique identifier. The `bulk_save_parsed_messages` method checks for existing messages before insertion to prevent duplicates.

2. **Conversation Model**: The `unique_together` constraint on `(session, conversation_id)` ensures each chat is only stored once per session. Conversations are created/updated via `update_or_create` patterns.

3. **Webhook Security**: The webhook endpoint (`/api/webhook/`) uses `AllowAny` permission to allow the WhatsApp Gateway to POST. This is acceptable as the gateway runs in the same Docker network.

4. **Database Indexes**: The `Message` model has indexes on `group_id`, `quoted_participant`, `msg_id`, and `session_id` for query performance.

5. **Media Conversion**: Audio messages in OGG/Opus format are automatically converted to MP3 using ffmpeg (see `convert_ogg_to_mp3` in `whatsapp_helper.py`).

6. **Session Limits**: Users are limited to 2 sessions to prevent abuse (enforced in `startSession.post`).

7. **Deprecated Code**: The `get_media` view contains deprecated `file_name` parameter support for backward compatibility. Use `message_id` parameter instead.

## Testing

The codebase currently lacks comprehensive tests. When adding tests:
- Use Django's TestCase for model/view tests
- Mock WhatsApp Gateway responses using `unittest.mock`
- Test message parsing with sample webhook payloads
- Verify S3 operations with moto library

## Database Models

- **Session_Data**: User WhatsApp sessions with phone number and connection timestamps
- **WhatsappContacts**: Contact information synced from WhatsApp
- **Conversation**: Individual chats and groups with last message tracking
- **Message**: All messages with media, quotes, and metadata
- **Session_Status**: Connection status history for health monitoring
- **Profile**: User profile extending Django User model
