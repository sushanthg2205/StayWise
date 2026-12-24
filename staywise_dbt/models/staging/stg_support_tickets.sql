select
    ticket_id,
    booking_id,
    guest_id,
    issue_type,
    priority,
    ticket_status,
    created_date,
    resolution_hours,
    description,
    _source_file,
    _batch_id,
    _ingested_at
from {{ source('staywise_silver', 'support_tickets') }}
