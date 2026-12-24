select
    g.guest_id,
    g.city as guest_city,
    g.country,
    g.signup_date,

    count(b.booking_id) as total_bookings,

    sum(case
        when lower(b.booking_status) = 'completed'
        then 1 else 0
    end) as completed_bookings,

    sum(case
        when lower(b.booking_status) in ('cancelled', 'canceled')
        then 1 else 0
    end) as cancelled_bookings,

    count(distinct b.property_id) as distinct_properties,

    min(b.booking_date) as first_booking_date,
    max(b.booking_date) as last_booking_date,

    coalesce(sum(b.support_ticket_count), 0)
        as support_tickets

from {{ ref('stg_guests') }} g

left join {{ ref('mart_booking_summary') }} b
    on g.guest_id = b.guest_id

group by
    g.guest_id,
    g.city,
    g.country,
    g.signup_date
