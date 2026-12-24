select
    property_id,
    host_id,
    property_name,
    property_type,
    city,
    nightly_rate,
    max_guests,
    amenities,
    is_active,
    _source_file,
    _batch_id,
    _ingested_at
from {{ source('staywise_silver', 'properties') }}
