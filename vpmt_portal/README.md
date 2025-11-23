# VPM Portal - Vendor Portal Management System

A comprehensive Django-based portal system with Active Directory integration, user management, and role-based access control.

## Features

- **User Authentication**
  - Django native authentication
  - Active Directory (LDAP) integration
  - Dual authentication support

- **User Management**
  - Create, read, update, delete users
  - User profiles with avatar support
  - Department and position tracking
  - AD user synchronization

- **Group & Permission Management**
  - Role-based access control
  - Group management with permissions
  - Fine-grained permission system

- **Audit Logging**
  - Track all user actions
  - IP address and user agent logging
  - Comprehensive activity history

- **Dynamic Menu System**
  - Permission-based menu rendering
  - Hierarchical menu structure
  - Easy menu management

- **REST API**
  - RESTful API endpoints
  - Token authentication
  - API documentation with Swagger

## Requirements

- Python 3.10+
- PostgreSQL 13+
- Redis (for Celery tasks)
- Active Directory (optional)

## Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd vpmt_portal
