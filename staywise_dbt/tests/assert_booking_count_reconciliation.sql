with source_count as (

    select count(*) as total
    from {{ ref('stg_bookings') }}

),

mart_count as (

    select count(*) as total
    from {{ ref('mart_booking_summary') }}

)

select
    s.total as source_count,
    m.total as mart_count

from source_count s
cross join mart_count m

where s.total <> m.total