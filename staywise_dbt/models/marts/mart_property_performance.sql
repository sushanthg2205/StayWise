select
    p.property_id,
    p.property_name,
    p.property_type,
    p.city,
    p.host_id,
    p.nightly_rate,
    p.max_guests,
    p.is_active,

    count(b.booking_id) as total_bookings,

    sum(case
        when lower(b.booking_status) = 'completed'
        then 1 else 0
    end) as completed_bookings,

    sum(case
        when lower(b.booking_status) in ('cancelled', 'canceled')
        then 1 else 0
    end) as cancelled_bookings,

    coalesce(sum(case
        when lower(b.booking_status) = 'completed'
        then b.total_amount else 0
    end), 0) as completed_booking_value,

    coalesce(sum(b.support_ticket_count), 0)
        as support_tickets

from {{ ref('stg_properties') }} p

left join {{ ref('mart_booking_summary') }} b
    on p.property_id = b.property_id

group by
    p.property_id,
    p.property_name,
    p.property_type,
    p.city,
    p.host_id,
    p.nightly_rate,
    p.max_guests,
    p.is_active
