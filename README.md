# Mini HR Dashboard — Leave Management System

A Flask + SQLite HR dashboard with full leave request tracking and approval workflow.

## Features
- **Employee Portal**: Apply for leave with leave type, dates, and reason; view personal leave history
- **Admin Dashboard**: View all leave requests, approve or reject them, add employees, HR statistics chart
- **Leave Types**: Casual, Sick, Earned, Maternity/Paternity, Emergency
- **Status Tracking**: Pending → Approved / Rejected
- **Flash Notifications**: Success/error feedback on all actions
- **Form Validation**: Date range checks, minimum reason length

## Setup

```bash
pip install flask
python app.py
```

Visit http://127.0.0.1:5000

## Routes
| Route | Description |
|---|---|
| `/` | Home — choose Admin or Employee portal |
| `/admin` | Admin dashboard with stats, leave requests, employee list |
| `/add_employee` | POST — add a new employee |
| `/leave/approve/<id>` | Admin approves a leave request |
| `/leave/reject/<id>` | Admin rejects a leave request |
| `/employee` | Employee portal — select profile |
| `/apply_leave/<id>` | GET/POST — apply for leave |
| `/my_leaves/<id>` | View personal leave history |

## Database Schema
- `employees(id, name, department, attendance)`
- `leave_requests(id, employee_id, leave_type, start_date, end_date, reason, status, applied_on)`
