# Team Management Implementation Summary

## Overview
Implemented a complete team/organisation management system allowing admins to create organisations, invite members, and share WhatsApp sessions within their organisation.

## What Was Implemented

### 1. Database Models (`team/models.py`)
- **Organisation**: Team/company entity with name, creator, and status
- **OrganisationMember**: User membership with roles (admin/member)
- **OrganisationInvitation**: UUID-based invitation system with expiry

### 2. Session Model Updates (`whatsapp/models.py`)
- Added `organisation` ForeignKey to `Session_Data` model
- Sessions can now belong to either a user (personal) or an organisation (shared)

### 3. Permission Classes (`team/permissions.py`)
- **IsOrganisationAdmin**: Checks if user is admin in organisation
- **IsOrganisationMember**: Checks if user is member of organisation
- **CanAccessSession**: Validates session access (personal or organisation-based)

### 4. API Endpoints

#### Organisation Management (`/team/organisation/`)
- **POST** `/team/organisation/` - Create organisation
- **GET** `/team/organisation/` - List user's organisations
- **GET** `/team/organisation/{id}/` - Get organisation details
- **PUT** `/team/organisation/{id}/` - Update organisation (admin only)
- **DELETE** `/team/organisation/{id}/` - Delete organisation (creator only)

#### Member Management
- **GET** `/team/organisation/{id}/members/` - List members
- **PUT** `/team/organisation/{id}/members/{user_id}/` - Update member role (admin only)
- **DELETE** `/team/organisation/{id}/members/{user_id}/` - Remove member (admin only)
- **POST** `/team/organisation/{id}/leave/` - Leave organisation

#### Invitation System
- **POST** `/team/organisation/{id}/invitations/` - Create invitation (returns UUID link)
- **GET** `/team/organisation/{id}/invitations/` - List invitations (admin only)
- **DELETE** `/team/organisation/{id}/invitations/{invitation_id}/` - Cancel invitation
- **GET** `/team/invitation/{token}/validate/` - Validate invitation token (public)
- **POST** `/team/invitation/{token}/accept/` - Accept invitation (logged-in users)

#### Updated Auth Endpoints
- **POST** `/users/register/` - Now accepts optional `invitation_token` parameter
- **POST** `/users/login/` - Now accepts optional `invitation_token` parameter

#### Updated Session Endpoints
- **POST** `/api/session/start/` - Now accepts optional `organisation_id` parameter
- **POST** `/api/session/list/` - Returns personal + organisation sessions
- **POST** `/api/session/active/list/` - Returns personal + organisation sessions

## Invitation Flow

### 1. Admin Creates Invitation
```http
POST /team/organisation/1/invitations/
{
  "role": "member",
  "email": "user@example.com"  // optional
}
```

Response:
```json
{
  "success": true,
  "invitation": {
    "token": "550e8400-e29b-41d4-a716-446655440000",
    "invitation_link": "https://yourapp.com/invite/550e8400-...",
    "role": "member",
    ...
  }
}
```

### 2. User Clicks Link → Frontend Validates
```http
GET /team/invitation/550e8400-e29b-41d4-a716-446655440000/validate/
```

Response:
```json
{
  "valid": true,
  "organisation_name": "Marketing Team",
  "role": "member",
  "invited_by": "admin_username",
  "expires_at": "2025-10-18T12:00:00Z"
}
```

### 3. User Registers/Logs In with Token
```http
POST /users/register/
{
  "username": "newuser",
  "email": "user@example.com",
  "password": "password123",
  "invitation_token": "550e8400-..."
}
```

Response:
```json
{
  "message": "Registration success",
  "access_token": "...",
  "refresh_token": "...",
  "organisation_joined": {
    "id": 1,
    "name": "Marketing Team",
    "role": "member"
  }
}
```

## Session Management with Organisations

### Creating Organisation Session
```http
POST /api/session/start/
{
  "organisation_id": 1  // optional - if provided, creates org session
}
```

### Listing Sessions
Sessions now include organisation info:
```json
{
  "success": "true",
  "session_list": [
    {
      "sessionId": "...",
      "phone_number": "+1234567890",
      "organisation_id": 1,
      "organisation_name": "Marketing Team",
      ...
    },
    {
      "sessionId": "...",
      "phone_number": "+9876543210",
      "organisation_id": null,  // personal session
      "organisation_name": null,
      ...
    }
  ]
}
```

## Access Control

### Personal Sessions
- Only the owner can access
- Limited to 2 sessions per user

### Organisation Sessions
- All active organisation members can access
- Only admins can create sessions
- Limited to 2 sessions per organisation

## Business Rules

1. **Organisation Creation**
   - Creator automatically becomes admin
   - Creator cannot be removed

2. **Invitations**
   - Valid for 7 days
   - One-time use (status changes to 'accepted')
   - Email is optional (for admin tracking only)

3. **Member Roles**
   - Admin: Can invite, remove members, create sessions, manage org
   - Member: Can access org sessions, view members

4. **Leaving Organisation**
   - Creator cannot leave (must delete org instead)
   - Admin must assign another admin before leaving (if only admin)

5. **Organisation Deletion**
   - Only creator can delete
   - Soft delete (sets is_active=False)
   - All members are deactivated

## Migration Instructions

When Docker is running, execute:
```bash
docker compose -f docker-compose-dev.yml exec backend python manage.py makemigrations team
docker compose -f docker-compose-dev.yml exec backend python manage.py makemigrations whatsapp
docker compose -f docker-compose-dev.yml exec backend python manage.py migrate
```

## Files Modified/Created

### New Files
- `team/models.py` - Organisation models
- `team/views.py` - Organisation API views
- `team/serializers.py` - Organisation serializers
- `team/permissions.py` - Custom permissions
- `team/urls.py` - URL routing

### Modified Files
- `whatsapp/models.py` - Added organisation field to Session_Data
- `whatsapp/views.py` - Updated session views for organisation support
- `users/views.py` - Updated Register/Login to handle invitation tokens
- `whatsapp_chat_viewer_backend/settings.py` - Added 'team' to INSTALLED_APPS
- `whatsapp_chat_viewer_backend/urls.py` - Added team URLs

## Testing Checklist

- [ ] Create organisation
- [ ] List organisations for user
- [ ] Update organisation name
- [ ] Create invitation and validate token
- [ ] Register new user with invitation token
- [ ] Login existing user with invitation token
- [ ] Create organisation session (admin only)
- [ ] List sessions (should show personal + org sessions)
- [ ] Update member role
- [ ] Remove member
- [ ] Leave organisation
- [ ] Delete organisation
- [ ] Verify session access control (members can access org sessions)

## Frontend Integration Notes

1. **Invitation Link Format**: `https://yourapp.com/invite/{token}`
2. **Validate Before Showing Forms**: Call `/team/invitation/{token}/validate/` first
3. **Pass Token on Auth**: Include `invitation_token` in register/login requests
4. **Organisation Selector**: Show organisation dropdown when creating sessions
5. **Session Grouping**: Group sessions by "Personal" and "Organisation: {name}"
