# Team Management API - CURL Examples

## Table of Contents
1. [Authentication](#authentication)
2. [Organisation Management](#organisation-management)
3. [Invitation Flow](#invitation-flow)
4. [Member Management](#member-management)
5. [Session Management](#session-management)

---

## Authentication

### 1. Register User (Without Invitation)
```bash
curl -X POST http://localhost:8000/users/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john_doe",
    "email": "john@example.com",
    "password": "securepass123",
    "password2": "securepass123",
    "first_name": "John",
    "last_name": "Doe"
  }'
```

**Response:**
```json
{
  "message": "Registration success",
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

### 2. Register User (With Invitation Token)
```bash
curl -X POST http://localhost:8000/users/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "jane_smith",
    "email": "jane@example.com",
    "password": "securepass123",
    "password2": "securepass123",
    "first_name": "Jane",
    "last_name": "Smith",
    "invitation_token": "550e8400-e29b-41d4-a716-446655440000"
  }'
```

**Response:**
```json
{
  "message": "Registration success",
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "organisation_joined": {
    "id": 1,
    "name": "Marketing Team",
    "role": "member"
  }
}
```

### 3. Login User (Without Invitation)
```bash
curl -X POST http://localhost:8000/users/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john_doe",
    "password": "securepass123"
  }'
```

**Response:**
```json
{
  "message": "Login Successful",
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

### 4. Login User (With Invitation Token)
```bash
curl -X POST http://localhost:8000/users/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "existing_user",
    "password": "securepass123",
    "invitation_token": "550e8400-e29b-41d4-a716-446655440000"
  }'
```

**Response:**
```json
{
  "message": "Login Successful",
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "organisation_joined": {
    "id": 1,
    "name": "Marketing Team",
    "role": "admin"
  }
}
```

---

## Organisation Management

### 5. Create Organisation
```bash
curl -X POST http://localhost:8000/team/organisation/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..." \
  -d '{
    "name": "Marketing Team"
  }'
```

**Response:**
```json
{
  "success": true,
  "organisation": {
    "id": 1,
    "name": "Marketing Team",
    "created_by": 1,
    "created_by_username": "john_doe",
    "created_at": "2025-10-11T10:30:00Z",
    "updated_at": "2025-10-11T10:30:00Z",
    "is_active": true,
    "members": [
      {
        "id": 1,
        "organisation": 1,
        "organisation_name": "Marketing Team",
        "user": 1,
        "user_info": {
          "id": 1,
          "username": "john_doe",
          "email": "john@example.com",
          "first_name": "John",
          "last_name": "Doe"
        },
        "role": "admin",
        "invited_by": null,
        "invited_by_username": null,
        "joined_at": "2025-10-11T10:30:00Z",
        "is_active": true
      }
    ]
  }
}
```

### 6. List User's Organisations
```bash
curl -X GET http://localhost:8000/team/organisation/ \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
```

**Response:**
```json
{
  "success": true,
  "organisations": [
    {
      "id": 1,
      "name": "Marketing Team",
      "created_by": 1,
      "created_by_username": "john_doe",
      "created_at": "2025-10-11T10:30:00Z",
      "updated_at": "2025-10-11T10:30:00Z",
      "is_active": true,
      "user_role": "admin"
    },
    {
      "id": 2,
      "name": "Sales Team",
      "created_by": 5,
      "created_by_username": "alice",
      "created_at": "2025-10-10T14:20:00Z",
      "updated_at": "2025-10-10T14:20:00Z",
      "is_active": true,
      "user_role": "member"
    }
  ],
  "count": 2
}
```

### 7. Get Organisation Details
```bash
curl -X GET http://localhost:8000/team/organisation/1/ \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
```

**Response:**
```json
{
  "success": true,
  "organisation": {
    "id": 1,
    "name": "Marketing Team",
    "created_by": 1,
    "created_by_username": "john_doe",
    "created_at": "2025-10-11T10:30:00Z",
    "updated_at": "2025-10-11T10:30:00Z",
    "is_active": true,
    "user_role": "admin",
    "members": [
      {
        "id": 1,
        "organisation": 1,
        "organisation_name": "Marketing Team",
        "user": 1,
        "user_info": {
          "id": 1,
          "username": "john_doe",
          "email": "john@example.com",
          "first_name": "John",
          "last_name": "Doe"
        },
        "role": "admin",
        "invited_by": null,
        "invited_by_username": null,
        "joined_at": "2025-10-11T10:30:00Z",
        "is_active": true
      },
      {
        "id": 2,
        "organisation": 1,
        "organisation_name": "Marketing Team",
        "user": 2,
        "user_info": {
          "id": 2,
          "username": "jane_smith",
          "email": "jane@example.com",
          "first_name": "Jane",
          "last_name": "Smith"
        },
        "role": "member",
        "invited_by": 1,
        "invited_by_username": "john_doe",
        "joined_at": "2025-10-11T11:15:00Z",
        "is_active": true
      }
    ]
  }
}
```

### 8. Update Organisation
```bash
curl -X PUT http://localhost:8000/team/organisation/1/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..." \
  -d '{
    "name": "Digital Marketing Team"
  }'
```

**Response:**
```json
{
  "success": true,
  "organisation": {
    "id": 1,
    "name": "Digital Marketing Team",
    "created_by": 1,
    "created_by_username": "john_doe",
    "created_at": "2025-10-11T10:30:00Z",
    "updated_at": "2025-10-11T12:00:00Z",
    "is_active": true
  }
}
```

### 9. Delete Organisation
```bash
curl -X DELETE http://localhost:8000/team/organisation/1/ \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
```

**Response:**
```json
{
  "success": true,
  "message": "Organisation deleted successfully"
}
```

**Error Response (Not Creator):**
```json
{
  "success": false,
  "error": "Only the organisation creator can delete it"
}
```

---

## Invitation Flow

### 10. Create Invitation (Admin Only)
```bash
curl -X POST http://localhost:8000/team/organisation/1/invitations/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..." \
  -d '{
    "role": "member",
    "email": "newuser@example.com"
  }'
```

**Response:**
```json
{
  "success": true,
  "invitation": {
    "id": 1,
    "organisation": 1,
    "organisation_name": "Marketing Team",
    "invited_by": 1,
    "invited_by_username": "john_doe",
    "role": "member",
    "token": "550e8400-e29b-41d4-a716-446655440000",
    "status": "pending",
    "email": "newuser@example.com",
    "created_at": "2025-10-11T10:45:00Z",
    "expires_at": "2025-10-18T10:45:00Z",
    "accepted_by": null,
    "accepted_by_username": null,
    "accepted_at": null,
    "invitation_link": "http://localhost:8000/invite/550e8400-e29b-41d4-a716-446655440000"
  }
}
```

### 11. Validate Invitation Token (Public - No Auth Required)
```bash
curl -X GET http://localhost:8000/team/invitation/550e8400-e29b-41d4-a716-446655440000/validate/
```

**Response (Valid):**
```json
{
  "valid": true,
  "organisation_name": "Marketing Team",
  "role": "member",
  "invited_by": "john_doe",
  "expires_at": "2025-10-18T10:45:00Z"
}
```

**Response (Expired):**
```json
{
  "valid": false,
  "error": "Invitation expired"
}
```

**Response (Already Used):**
```json
{
  "valid": false,
  "error": "Invitation already used"
}
```

**Response (Cancelled):**
```json
{
  "valid": false,
  "error": "Invitation cancelled"
}
```

**Response (Invalid Token):**
```json
{
  "valid": false,
  "error": "Invalid invitation"
}
```

### 12. Accept Invitation (For Already Logged-In Users)
```bash
curl -X POST http://localhost:8000/team/invitation/550e8400-e29b-41d4-a716-446655440000/accept/ \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
```

**Response:**
```json
{
  "success": true,
  "organisation": {
    "id": 1,
    "name": "Marketing Team",
    "role": "member"
  }
}
```

**Error Response (Already Member):**
```json
{
  "success": false,
  "error": "You are already a member of this organisation"
}
```

### 13. List All Invitations (Admin Only)
```bash
curl -X GET http://localhost:8000/team/organisation/1/invitations/ \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
```

**Response:**
```json
{
  "success": true,
  "invitations": [
    {
      "id": 1,
      "organisation": 1,
      "organisation_name": "Marketing Team",
      "invited_by": 1,
      "invited_by_username": "john_doe",
      "role": "member",
      "token": "550e8400-e29b-41d4-a716-446655440000",
      "status": "accepted",
      "email": "jane@example.com",
      "created_at": "2025-10-11T10:45:00Z",
      "expires_at": "2025-10-18T10:45:00Z",
      "accepted_by": 2,
      "accepted_by_username": "jane_smith",
      "accepted_at": "2025-10-11T11:15:00Z",
      "invitation_link": "http://localhost:8000/invite/550e8400-e29b-41d4-a716-446655440000"
    },
    {
      "id": 2,
      "organisation": 1,
      "organisation_name": "Marketing Team",
      "invited_by": 1,
      "invited_by_username": "john_doe",
      "role": "admin",
      "token": "660f9500-f39c-52e5-b827-557766551111",
      "status": "pending",
      "email": null,
      "created_at": "2025-10-11T12:00:00Z",
      "expires_at": "2025-10-18T12:00:00Z",
      "accepted_by": null,
      "accepted_by_username": null,
      "accepted_at": null,
      "invitation_link": "http://localhost:8000/invite/660f9500-f39c-52e5-b827-557766551111"
    }
  ],
  "count": 2
}
```

### 14. Cancel Invitation (Admin Only)
```bash
curl -X DELETE http://localhost:8000/team/organisation/1/invitations/2/ \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
```

**Response:**
```json
{
  "success": true,
  "message": "Invitation cancelled successfully"
}
```

**Error Response (Already Accepted):**
```json
{
  "success": false,
  "error": "Cannot cancel invitation with status: accepted"
}
```

---

## Member Management

### 15. List Organisation Members
```bash
curl -X GET http://localhost:8000/team/organisation/1/members/ \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
```

**Response:**
```json
{
  "success": true,
  "members": [
    {
      "id": 1,
      "organisation": 1,
      "organisation_name": "Marketing Team",
      "user": 1,
      "user_info": {
        "id": 1,
        "username": "john_doe",
        "email": "john@example.com",
        "first_name": "John",
        "last_name": "Doe"
      },
      "role": "admin",
      "invited_by": null,
      "invited_by_username": null,
      "joined_at": "2025-10-11T10:30:00Z",
      "is_active": true
    },
    {
      "id": 2,
      "organisation": 1,
      "organisation_name": "Marketing Team",
      "user": 2,
      "user_info": {
        "id": 2,
        "username": "jane_smith",
        "email": "jane@example.com",
        "first_name": "Jane",
        "last_name": "Smith"
      },
      "role": "member",
      "invited_by": 1,
      "invited_by_username": "john_doe",
      "joined_at": "2025-10-11T11:15:00Z",
      "is_active": true
    }
  ],
  "count": 2
}
```

### 16. Update Member Role (Admin Only)
```bash
curl -X PUT http://localhost:8000/team/organisation/1/members/2/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..." \
  -d '{
    "role": "admin"
  }'
```

**Response:**
```json
{
  "success": true,
  "member": {
    "id": 2,
    "organisation": 1,
    "organisation_name": "Marketing Team",
    "user": 2,
    "user_info": {
      "id": 2,
      "username": "jane_smith",
      "email": "jane@example.com",
      "first_name": "Jane",
      "last_name": "Smith"
    },
    "role": "admin",
    "invited_by": 1,
    "invited_by_username": "john_doe",
    "joined_at": "2025-10-11T11:15:00Z",
    "is_active": true
  }
}
```

**Error Response (Demoting Only Admin):**
```json
{
  "success": false,
  "error": "Cannot demote yourself. Assign another admin first."
}
```

### 17. Remove Member (Admin Only)
```bash
curl -X DELETE http://localhost:8000/team/organisation/1/members/3/ \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
```

**Response:**
```json
{
  "success": true,
  "message": "Member removed successfully"
}
```

**Error Response (Removing Creator):**
```json
{
  "success": false,
  "error": "Cannot remove organisation creator"
}
```

**Error Response (Removing Only Admin):**
```json
{
  "success": false,
  "error": "Cannot remove yourself. Assign another admin first."
}
```

### 18. Leave Organisation
```bash
curl -X POST http://localhost:8000/team/organisation/1/leave/ \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
```

**Response:**
```json
{
  "success": true,
  "message": "Successfully left the organisation"
}
```

**Error Response (Creator Trying to Leave):**
```json
{
  "success": false,
  "error": "Organisation creator cannot leave. Delete the organisation instead."
}
```

**Error Response (Only Admin):**
```json
{
  "success": false,
  "error": "You are the only admin. Assign another admin before leaving."
}
```

---

## Session Management

### 19. Create Personal Session
```bash
curl -X POST http://localhost:8000/api/session/start/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..." \
  -d '{}'
```

**Response:**
```json
{
  "success": true,
  "message": "Session initiated successfully",
  "sessionID": "a3f5c8d2-4e7a-11ed-bdc3-0242ac120002"
}
```

### 20. Create Organisation Session (Admin Only)
```bash
curl -X POST http://localhost:8000/api/session/start/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..." \
  -d '{
    "organisation_id": 1
  }'
```

**Response:**
```json
{
  "success": true,
  "message": "Session initiated successfully",
  "sessionID": "b4e6d9e3-5f8b-22fe-cde4-1353bd231113"
}
```

**Error Response (Not Admin):**
```json
{
  "success": false,
  "error": "Only organisation admins can create sessions"
}
```

**Error Response (Session Limit Reached):**
```json
{
  "success": true,
  "sessionID": "existing-session-id"
}
```

### 21. List Active Sessions
```bash
curl -X POST http://localhost:8000/api/session/active/list/ \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
```

**Response:**
```json
{
  "success": "true",
  "session_list": [
    {
      "id": 1,
      "user_id": 1,
      "created_at": "2025-10-11T10:50:00Z",
      "sessionId": "a3f5c8d2-4e7a-11ed-bdc3-0242ac120002",
      "updated_at": "2025-10-11T10:50:00Z",
      "is_active": true,
      "session_name": "Personal WhatsApp",
      "description": "My personal account",
      "phone_number": "+1234567890",
      "organisation_id": null,
      "organisation_name": null
    },
    {
      "id": 2,
      "user_id": 1,
      "created_at": "2025-10-11T11:00:00Z",
      "sessionId": "b4e6d9e3-5f8b-22fe-cde4-1353bd231113",
      "updated_at": "2025-10-11T11:00:00Z",
      "is_active": true,
      "session_name": "Marketing Team Account",
      "description": "Team WhatsApp",
      "phone_number": "+9876543210",
      "organisation_id": 1,
      "organisation_name": "Marketing Team"
    }
  ],
  "session_count": 2
}
```

### 22. List All Sessions
```bash
curl -X POST http://localhost:8000/api/session/list/ \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
```

**Response:**
```json
{
  "success": "true",
  "session_list": [
    {
      "id": 1,
      "user_id": 1,
      "created_at": "2025-10-11T10:50:00Z",
      "sessionId": "a3f5c8d2-4e7a-11ed-bdc3-0242ac120002",
      "updated_at": "2025-10-11T10:50:00Z",
      "is_active": true,
      "session_name": "Personal WhatsApp",
      "description": "My personal account",
      "phone_number": "+1234567890",
      "organisation_id": null,
      "organisation_name": null
    },
    {
      "id": 2,
      "user_id": 1,
      "created_at": "2025-10-11T11:00:00Z",
      "sessionId": "b4e6d9e3-5f8b-22fe-cde4-1353bd231113",
      "updated_at": "2025-10-11T11:00:00Z",
      "is_active": true,
      "session_name": "Marketing Team Account",
      "description": "Team WhatsApp",
      "phone_number": "+9876543210",
      "organisation_id": 1,
      "organisation_name": "Marketing Team"
    },
    {
      "id": 3,
      "user_id": 5,
      "created_at": "2025-10-10T14:30:00Z",
      "sessionId": "c5f7e0f4-6g9c-33gf-def5-2464ce342224",
      "updated_at": "2025-10-10T14:30:00Z",
      "is_active": false,
      "session_name": "Old Account",
      "description": null,
      "phone_number": "+1122334455",
      "organisation_id": null,
      "organisation_name": null
    }
  ],
  "session_count": 3
}
```

---

## Common Error Responses

### Authentication Error
```json
{
  "detail": "Authentication credentials were not provided."
}
```

### Permission Denied
```json
{
  "detail": "You do not have permission to perform this action."
}
```

### Invalid Token
```json
{
  "detail": "Given token not valid for any token type",
  "code": "token_not_valid",
  "messages": [
    {
      "token_class": "AccessToken",
      "token_type": "access",
      "message": "Token is invalid or expired"
    }
  ]
}
```

### Validation Error
```json
{
  "message": "Registration failed",
  "details": {
    "password2": ["This field is required."]
  }
}
```

---

## Testing Workflow

### Complete Flow Example:

1. **Admin creates organisation**
```bash
# Register admin
curl -X POST http://localhost:8000/users/register/ \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","email":"admin@test.com","password":"test123","password2":"test123"}'

# Create organisation
curl -X POST http://localhost:8000/team/organisation/ \
  -H "Authorization: Bearer {token}" \
  -d '{"name":"Test Org"}'
```

2. **Admin creates invitation**
```bash
curl -X POST http://localhost:8000/team/organisation/1/invitations/ \
  -H "Authorization: Bearer {token}" \
  -d '{"role":"member","email":"newuser@test.com"}'
```

3. **New user validates invitation**
```bash
curl -X GET http://localhost:8000/team/invitation/{token}/validate/
```

4. **New user registers with token**
```bash
curl -X POST http://localhost:8000/users/register/ \
  -H "Content-Type: application/json" \
  -d '{"username":"newuser","email":"newuser@test.com","password":"test123","password2":"test123","invitation_token":"{token}"}'
```

5. **Admin creates org session**
```bash
curl -X POST http://localhost:8000/api/session/start/ \
  -H "Authorization: Bearer {admin_token}" \
  -d '{"organisation_id":1}'
```

6. **Member accesses org session**
```bash
curl -X POST http://localhost:8000/api/session/list/ \
  -H "Authorization: Bearer {member_token}"
```
