select
    host_id,
    host_name,
    email,
    city,
    host_since,
    is_verified,
    _source_file,
    _batch_id,
    _ingested_at
from {{ source('staywise_silver', 'hosts') }}
