-- Q1: Total Cleaned Delivered Orders

SELECT
    COUNT(*) AS total_delivered_orders
FROM read_csv_auto(
    'data/cleaned_delivered_orders.csv'
);


-- Q2: City-wise Net GMV since launch

WITH delivered_since_launch AS (
    SELECT
        order_id,
        city,
        CAST(created_at_ist AS TIMESTAMPTZ) AS order_date,
        CAST(gmv AS DOUBLE) AS gmv
    FROM read_csv_auto('data/cleaned_delivered_orders.csv')
    WHERE CAST(created_at_ist AS TIMESTAMPTZ)
        >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
),

city_delivered AS (
    SELECT
        city,
        SUM(gmv) AS delivered_gmv
    FROM delivered_since_launch
    GROUP BY city
),

refunds AS (
    SELECT
        order_id,
        CAST(gmv AS DOUBLE) AS refund_gmv
    FROM read_csv_auto('data/cleaned_orders_with_refunds.csv')
    WHERE status = 'REFUNDED'
),

city_refunds AS (
    SELECT
        d.city,
        SUM(ABS(r.refund_gmv)) AS refunded_gmv
    FROM refunds r
    INNER JOIN delivered_since_launch d
        ON regexp_replace(r.order_id, '-R$', '') = d.order_id
    GROUP BY d.city
)

SELECT
    d.city,
    ROUND(d.delivered_gmv, 2) AS delivered_gmv,
    ROUND(COALESCE(r.refunded_gmv, 0), 2) AS refunded_gmv,
    ROUND(
        d.delivered_gmv - COALESCE(r.refunded_gmv, 0),
        2
    ) AS net_gmv
FROM city_delivered d
LEFT JOIN city_refunds r
    ON d.city = r.city
ORDER BY net_gmv DESC;



-- Q3: Night Order Share since launch

WITH orders AS (
    SELECT
        order_id,
        EXTRACT(
            HOUR FROM CAST(created_at_ist AS TIMESTAMPTZ)
            AT TIME ZONE 'Asia/Kolkata'
        ) AS order_hour
    FROM read_csv_auto('data/cleaned_delivered_orders.csv')
    WHERE CAST(created_at_ist AS TIMESTAMPTZ)
        >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
)

SELECT
    COUNT(*) AS total_orders,

    SUM(
        CASE
            WHEN order_hour >= 0 AND order_hour < 4
            THEN 1 ELSE 0
        END
    ) AS night_orders,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN order_hour >= 0 AND order_hour < 4
                THEN 1 ELSE 0
            END
        ) / COUNT(*),
        2
    ) AS night_order_share_percentage

FROM orders;


-- Q4: AOV Night vs Day since launch

WITH orders AS (
    SELECT
        CAST(gmv AS DOUBLE) AS gmv,

        EXTRACT(
            HOUR FROM
            CAST(created_at_ist AS TIMESTAMPTZ)
            AT TIME ZONE 'Asia/Kolkata'
        ) AS order_hour

    FROM read_csv_auto('data/cleaned_delivered_orders.csv')

    WHERE CAST(created_at_ist AS TIMESTAMPTZ)
        >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
)

SELECT
    CASE
        WHEN order_hour < 4 THEN 'Night'
        ELSE 'Day'
    END AS period,

    COUNT(*) AS total_orders,

    ROUND(SUM(gmv), 2) AS total_gmv,

    ROUND(AVG(gmv), 2) AS average_order_value

FROM orders

GROUP BY period

ORDER BY
    CASE WHEN period = 'Day' THEN 1 ELSE 2 END;


-- Q5: On-time delivery percentage - Day vs Night

WITH orders AS (
    SELECT
        delivered_minutes,
        promised_minutes,

        EXTRACT(
            HOUR FROM
            CAST(created_at_ist AS TIMESTAMPTZ)
            AT TIME ZONE 'Asia/Kolkata'
        ) AS order_hour

    FROM read_csv_auto('data/cleaned_delivered_orders.csv')

    WHERE CAST(created_at_ist AS TIMESTAMPTZ)
        >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
),

classified AS (
    SELECT
        CASE
            WHEN order_hour < 4 THEN 'Night'
            ELSE 'Day'
        END AS period,

        CASE
            WHEN delivered_minutes <= promised_minutes
            THEN 1
            ELSE 0
        END AS is_on_time

    FROM orders
)

SELECT
    period,
    COUNT(*) AS total_orders,
    SUM(is_on_time) AS on_time_orders,

    ROUND(
        100.0 * SUM(is_on_time) / COUNT(*),
        2
    ) AS on_time_percentage

FROM classified

GROUP BY period

ORDER BY
    CASE WHEN period = 'Day' THEN 1 ELSE 2 END;



-- Q6: Contribution Margin - Day vs Night

WITH delivered AS (
    SELECT
        CAST(created_at_ist AS TIMESTAMPTZ) AS order_ts,
        CAST(gmv AS DOUBLE) AS gmv,
        CAST(discount AS DOUBLE) AS discount,
        CAST(delivery_fee AS DOUBLE) AS delivery_fee
    FROM read_csv_auto('data/cleaned_delivered_orders.csv')
),

orders AS (
    SELECT
        *,
        EXTRACT(
            HOUR FROM order_ts AT TIME ZONE 'Asia/Kolkata'
        ) AS order_hour
    FROM delivered
    WHERE order_ts >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
),

order_costs AS (
    SELECT
        CASE
            WHEN o.order_hour < 4 THEN 'Night'
            ELSE 'Day'
        END AS period,

        (o.gmv - o.discount) * 0.22
            + o.delivery_fee AS net_revenue,

        CAST(r.rider_cost_per_order AS DOUBLE) AS rider_cost

    FROM orders o
    INNER JOIN read_csv_auto('cost_rider_by_hour.csv') r
        ON o.order_hour = r.hour
),

period_summary AS (
    SELECT
        period,
        COUNT(*) AS total_orders,
        SUM(net_revenue) AS net_revenue,
        SUM(rider_cost) AS rider_cost,
        COUNT(*) * 7.0 AS packaging_cost
    FROM order_costs
    GROUP BY period
),

calendar_nights AS (
    SELECT
        CAST(day AS DATE) AS night_date
    FROM generate_series(
        DATE '2026-09-28',
        (
            SELECT MAX(
                CAST(
                    CAST(created_at_ist AS TIMESTAMPTZ)
                    AT TIME ZONE 'Asia/Kolkata'
                    AS DATE
                )
            )
            FROM read_csv_auto('data/cleaned_orders_with_refunds.csv')
        ),
        INTERVAL 1 DAY
    ) AS dates(day)
),

night_store_cost AS (
    SELECT
        COUNT(*) * 2300.0 AS total_store_cost
    FROM read_csv_auto('stores.csv') s
    CROSS JOIN calendar_nights n
    WHERE s.night_enabled = TRUE
)

SELECT
    p.period,
    p.total_orders,

    ROUND(p.net_revenue, 2) AS net_revenue,
    ROUND(p.rider_cost, 2) AS rider_cost,
    ROUND(p.packaging_cost, 2) AS packaging_cost,

    ROUND(
        CASE
            WHEN p.period = 'Night'
            THEN n.total_store_cost
            ELSE 0
        END,
        2
    ) AS night_store_cost,

    ROUND(
        p.net_revenue
        - p.rider_cost
        - p.packaging_cost
        - CASE
            WHEN p.period = 'Night'
            THEN n.total_store_cost
            ELSE 0
          END,
        2
    ) AS total_contribution_margin,

    ROUND(
        (
            p.net_revenue
            - p.rider_cost
            - p.packaging_cost
            - CASE
                WHEN p.period = 'Night'
                THEN n.total_store_cost
                ELSE 0
              END
        ) / p.total_orders,
        2
    ) AS contribution_margin_per_order

FROM period_summary p
CROSS JOIN night_store_cost n

ORDER BY
    CASE WHEN p.period = 'Day' THEN 1 ELSE 2 END;



-- Q7: City-wise Night Contribution Margin per Order

WITH calendar_nights AS (
    SELECT CAST(day AS DATE) AS night_date
    FROM generate_series(
        DATE '2026-09-28',
        (
            SELECT MAX(
                CAST(
                    CAST(created_at_ist AS TIMESTAMPTZ)
                    AT TIME ZONE 'Asia/Kolkata'
                    AS DATE
                )
            )
            FROM read_csv_auto('data/cleaned_orders_with_refunds.csv')
        ),
        INTERVAL 1 DAY
    ) AS dates(day)
),

night_orders AS (
    SELECT
        o.order_id,
        o.city,
        CAST(o.gmv AS DOUBLE) AS gmv,
        CAST(o.discount AS DOUBLE) AS discount,
        CAST(o.delivery_fee AS DOUBLE) AS delivery_fee,

        EXTRACT(
            HOUR FROM
            CAST(o.created_at_ist AS TIMESTAMPTZ)
            AT TIME ZONE 'Asia/Kolkata'
        ) AS order_hour

    FROM read_csv_auto('data/cleaned_delivered_orders.csv') o

    WHERE CAST(o.created_at_ist AS TIMESTAMPTZ)
        >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
),

night_financials AS (
    SELECT
        city,
        COUNT(*) AS night_orders,

        SUM(
            (gmv - discount) * 0.22 + delivery_fee
        ) AS net_revenue,

        COUNT(*) * 58.0 AS rider_cost,
        COUNT(*) * 7.0 AS packaging_cost

    FROM night_orders
    WHERE order_hour >= 0 AND order_hour < 4
    GROUP BY city
),

city_store_cost AS (
    SELECT
        s.city,
        COUNT(*) * 2300.0 AS night_store_cost

    FROM read_csv_auto('stores.csv') s
    CROSS JOIN calendar_nights n

    WHERE s.night_enabled = TRUE
    GROUP BY s.city
)

SELECT
    f.city,
    f.night_orders,

    ROUND(f.net_revenue, 2) AS net_revenue,
    ROUND(f.rider_cost, 2) AS rider_cost,
    ROUND(f.packaging_cost, 2) AS packaging_cost,

    ROUND(COALESCE(s.night_store_cost, 0), 2)
        AS night_store_cost,

    ROUND(
        f.net_revenue
        - f.rider_cost
        - f.packaging_cost
        - COALESCE(s.night_store_cost, 0),
        2
    ) AS total_contribution_margin,

    ROUND(
        (
            f.net_revenue
            - f.rider_cost
            - f.packaging_cost
            - COALESCE(s.night_store_cost, 0)
        ) / f.night_orders,
        2
    ) AS contribution_margin_per_order

FROM night_financials f

LEFT JOIN city_store_cost s
    ON f.city = s.city

ORDER BY contribution_margin_per_order ASC;



-- Q8: Night Repeat Customer Rate

WITH night_orders AS (
    SELECT
        customer_id,
        order_id,

        EXTRACT(
            HOUR FROM
            CAST(created_at_ist AS TIMESTAMPTZ)
            AT TIME ZONE 'Asia/Kolkata'
        ) AS order_hour

    FROM read_csv_auto('data/cleaned_delivered_orders.csv')

    WHERE CAST(created_at_ist AS TIMESTAMPTZ)
        >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
),

customer_night_counts AS (
    SELECT
        customer_id,
        COUNT(order_id) AS night_order_count

    FROM night_orders

    WHERE order_hour >= 0 AND order_hour < 4

    GROUP BY customer_id
)

SELECT
    COUNT(*) AS total_night_customers,

    SUM(
        CASE
            WHEN night_order_count >= 2 THEN 1
            ELSE 0
        END
    ) AS repeat_customers,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN night_order_count >= 2 THEN 1
                ELSE 0
            END
        ) / COUNT(*),
        2
    ) AS night_repeat_rate_percentage

FROM customer_night_counts;


-- Q9: Correct Refund Rate - Day vs Night

WITH delivered AS (
    SELECT
        order_id,
        CAST(gmv AS DOUBLE) AS delivered_gmv,

        CASE
            WHEN EXTRACT(
                HOUR FROM
                CAST(created_at_ist AS TIMESTAMPTZ)
                AT TIME ZONE 'Asia/Kolkata'
            ) < 4
            THEN 'Night'
            ELSE 'Day'
        END AS period

    FROM read_csv_auto('data/cleaned_delivered_orders.csv')

    WHERE CAST(created_at_ist AS TIMESTAMPTZ)
        >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
),

refunds AS (
    SELECT
        regexp_replace(order_id, '-R$', '') AS original_order_id,
        ABS(CAST(gmv AS DOUBLE)) AS refunded_gmv

    FROM read_csv_auto('data/cleaned_orders_with_refunds.csv')

    WHERE status = 'REFUNDED'
),

delivered_summary AS (
    SELECT
        period,
        SUM(delivered_gmv) AS total_delivered_gmv
    FROM delivered
    GROUP BY period
),

refund_summary AS (
    SELECT
        d.period,
        SUM(r.refunded_gmv) AS total_refunded_gmv

    FROM refunds r

    INNER JOIN delivered d
        ON r.original_order_id = d.order_id

    GROUP BY d.period
)

SELECT
    d.period,

    ROUND(d.total_delivered_gmv, 2)
        AS delivered_gmv,

    ROUND(COALESCE(r.total_refunded_gmv, 0), 2)
        AS refunded_gmv,

    ROUND(
        100.0 * COALESCE(r.total_refunded_gmv, 0)
        / d.total_delivered_gmv,
        2
    ) AS refund_rate_percentage

FROM delivered_summary d

LEFT JOIN refund_summary r
    ON d.period = r.period

ORDER BY
    CASE WHEN d.period = 'Day' THEN 1 ELSE 2 END;




-- Q10: Duplicate Order Rows Removed

SELECT
    COUNT(*) AS raw_total_rows,

    COUNT(DISTINCT order_id) AS unique_order_ids,

    COUNT(*) - COUNT(DISTINCT order_id)
        AS duplicate_rows_removed

FROM read_csv_auto('orders.csv');





-- Q11: Raw rows with UTC timestamps

SELECT
    COUNT(*) AS raw_total_rows,

    SUM(
        CASE
            WHEN regexp_matches(created_at, 'Z$')
            THEN 1
            ELSE 0
        END
    ) AS utc_timestamp_rows,

    SUM(
        CASE
            WHEN NOT regexp_matches(created_at, 'Z$')
            THEN 1
            ELSE 0
        END
    ) AS non_utc_timestamp_rows

FROM read_csv(
    'orders.csv',
    all_varchar = true
);





-- Q12: Free Delivery Experiment Analysis

WITH night_orders AS (
    SELECT
        customer_id,

        COUNT(*) AS night_order_count

    FROM read_csv_auto('data/cleaned_delivered_orders.csv')

    WHERE
        CAST(created_at_ist AS TIMESTAMPTZ)
            >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'

        AND EXTRACT(
            HOUR FROM
            CAST(created_at_ist AS TIMESTAMPTZ)
            AT TIME ZONE 'Asia/Kolkata'
        ) >= 0

        AND EXTRACT(
            HOUR FROM
            CAST(created_at_ist AS TIMESTAMPTZ)
            AT TIME ZONE 'Asia/Kolkata'
        ) < 4

    GROUP BY customer_id
),

customer_experiment AS (
    SELECT
        e.customer_id,
        e.experiment_group,

        COALESCE(n.night_order_count, 0)
            AS night_order_count

    FROM read_csv_auto('experiment_assignment.csv') e

    LEFT JOIN night_orders n
        ON e.customer_id = n.customer_id
),

group_metrics AS (
    SELECT
        experiment_group,

        COUNT(DISTINCT customer_id) AS assigned_users,

        SUM(night_order_count) AS total_night_orders,

        AVG(night_order_count) AS avg_night_orders_per_user

    FROM customer_experiment

    GROUP BY experiment_group
),

lift_calculation AS (
    SELECT
        100.0 *
        (
            MAX(CASE
                WHEN experiment_group = 'free_delivery'
                THEN avg_night_orders_per_user
            END)
            -
            MAX(CASE
                WHEN experiment_group = 'control'
                THEN avg_night_orders_per_user
            END)
        )
        /
        MAX(CASE
            WHEN experiment_group = 'control'
            THEN avg_night_orders_per_user
        END) AS percentage_lift

    FROM group_metrics
)

SELECT
    g.experiment_group,
    g.assigned_users,
    g.total_night_orders,

    ROUND(g.avg_night_orders_per_user, 4)
        AS avg_night_orders_per_user,

    ROUND(l.percentage_lift, 2)
        AS percentage_lift

FROM group_metrics g
CROSS JOIN lift_calculation l

ORDER BY
    CASE
        WHEN g.experiment_group = 'control' THEN 1
        ELSE 2
    END;
