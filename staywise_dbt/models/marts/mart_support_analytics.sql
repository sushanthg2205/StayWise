select
    issue_type,
    priority,
    ticket_status,
    count(*) as ticket_count,
    avg(resolution_hours) as average_resolution_hours,
    min(created_date) as first_ticket_date,
    max(created_date) as last_ticket_date

from {{ ref('stg_support_tickets') }}

group by
    issue_type,
    priority,
    ticket_status
