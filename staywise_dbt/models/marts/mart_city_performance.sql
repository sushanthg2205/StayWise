select
    property_city,
    currency,
    count(*) as total_bookings,
    count(distinct property_id) as booked_properties,
    count(distinct guest_id) as unique_guests,

    sum(case
        when lower(booking_status) = 'completed'
        then 1 else 0
    end) as completed_bookings,

    sum(case
        when lower(booking_status) in ('cancelled', 'canceled')
        then 1 else 0
    end) as cancelled_bookings,

    sum(case
        when lower(booking_status) = 'completed'
        then total_amount else 0
    end) as completed_booking_value,

    round(
        100.0 * sum(case
            when lower(booking_status) in ('cancelled', 'canceled')
            then 1 else 0
        end) / nullif(count(*), 0),
        2
    ) as cancellation_rate_pct,

    sum(support_ticket_count) as support_tickets

from {{ ref('mart_booking_summary') }}

group by
    property_city,
    currency
