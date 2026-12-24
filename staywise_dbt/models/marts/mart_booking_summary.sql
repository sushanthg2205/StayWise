with payment_summary as (

    select
        booking_id,
        count(*) as payment_count,
        sum(payment_amount) as attempted_payment_amount,
        sum(
            case
                when lower(payment_status) in ('paid', 'success', 'completed')
                then payment_amount
                else 0
            end
        ) as successful_payment_amount
    from {{ ref('stg_payments') }}
    group by booking_id

),

review_summary as (

    select
        booking_id,
        count(*) as review_count,
        avg(rating) as average_rating
    from {{ ref('stg_reviews') }}
    group by booking_id

),

ticket_summary as (

    select
        booking_id,
        count(*) as support_ticket_count
    from {{ ref('stg_support_tickets') }}
    group by booking_id

)

select
    b.booking_id,
    b.guest_id,
    b.property_id,
    p.host_id,
    p.property_type,
    p.city as property_city,
    b.booking_date,
    b.check_in_date,
    b.check_out_date,
    b.nights,
    b.guest_count,
    b.booking_status,
    b.total_amount,
    b.currency,
    coalesce(pay.payment_count, 0) as payment_count,
    coalesce(pay.attempted_payment_amount, 0)
        as attempted_payment_amount,
    coalesce(pay.successful_payment_amount, 0)
        as successful_payment_amount,
    coalesce(r.review_count, 0) as review_count,
    r.average_rating,
    coalesce(t.support_ticket_count, 0) as support_ticket_count

from {{ ref('stg_bookings') }} b

left join {{ ref('stg_properties') }} p
    on b.property_id = p.property_id

left join payment_summary pay
    on b.booking_id = pay.booking_id

left join review_summary r
    on b.booking_id = r.booking_id

left join ticket_summary t
    on b.booking_id = t.booking_id