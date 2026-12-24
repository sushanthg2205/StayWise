select
    payment_id,
    booking_id,
    payment_date,
    payment_method,
    payment_amount,
    payment_status,
    currency,
    _source_file,
    _batch_id,
    _ingested_at
from {{ source('staywise_silver', 'payments') }}
