select
    guest_id,
    guest_name,
    email,
    city,
    country,
    signup_date,
    _source_file,
    _batch_id,
    _ingested_at
from {{ source('staywise_silver', 'guests') }}
