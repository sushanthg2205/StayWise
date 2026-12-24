select
    booking_id,
    guest_id,
    property_id,
    booking_date,
    check_in_date,
    check_out_date,
    nights,
    guest_count,
    booking_status,
    total_amount,
    currency,
    _source_file,
    _batch_id,
    _ingested_at
from {{ source('staywise_silver', 'bookings') }}
