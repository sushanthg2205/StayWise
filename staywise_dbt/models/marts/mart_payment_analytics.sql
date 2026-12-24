select
    payment_method,
    payment_status,
    currency,
    count(*) as payment_count,
    count(distinct booking_id) as booking_count,
    sum(payment_amount) as payment_amount,
    avg(payment_amount) as average_payment_amount

from {{ ref('stg_payments') }}

group by
    payment_method,
    payment_status,
    currency
