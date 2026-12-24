select
    review_id,
    booking_id,
    guest_id,
    property_id,
    rating,
    review_text,
    review_date,
    _source_file,
    _batch_id,
    _ingested_at
from {{ source('staywise_silver', 'reviews') }}
