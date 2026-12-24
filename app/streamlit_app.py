
"""StayWise - Vacation Rental Analytics and Guest Support Platform."""

from pathlib import Path
import sys

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st


# --------------------------------------------------
# Project configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.guest_support_agent import GuestSupportAgent


DATABASE_PATH = (
    PROJECT_ROOT / "data" / "warehouse" / "staywise.duckdb"
)

st.set_page_config(
    page_title="StayWise Intelligence Platform",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# Database utilities
# --------------------------------------------------

@st.cache_data(ttl=300)
def load_data(sql, params=None):
    """Load analytics data from DuckDB in read-only mode."""

    with duckdb.connect(
        str(DATABASE_PATH),
        read_only=True
    ) as conn:
        return conn.execute(sql, params or []).fetchdf()


@st.cache_resource
def get_support_agent():
    """Create one reusable Guest Support Agent."""
    return GuestSupportAgent()


def format_inr(value):
    """Format monetary values in Indian rupees."""

    if pd.isna(value):
        return "₹0"

    return f"₹{float(value):,.0f}"


def format_percentage(numerator, denominator):
    """Calculate percentage safely."""

    if not denominator:
        return "0.00%"

    return f"{100 * numerator / denominator:.2f}%"


# --------------------------------------------------
# Database validation
# --------------------------------------------------

if not DATABASE_PATH.exists():
    st.error(
        f"Warehouse not found: {DATABASE_PATH}"
    )
    st.stop()


# --------------------------------------------------
# Sidebar navigation
# --------------------------------------------------

st.sidebar.title("🏠 StayWise")

st.sidebar.caption(
    "Vacation Rental Intelligence Platform"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Executive Overview",
        "Booking Analytics",
        "City Analytics",
        "Property Analytics",
        "Payment Analytics",
        "Support Analytics",
        "Guest Support Copilot",
        "About Project",
    ]
)

st.sidebar.divider()

if st.sidebar.button("Refresh dashboard data"):
    load_data.clear()
    st.rerun()

st.sidebar.caption("Warehouse: DuckDB")
st.sidebar.caption("Data models: Gold + dbt")
st.sidebar.caption("AI: FAISS + Sentence Transformers")


# --------------------------------------------------
# Executive Overview
# --------------------------------------------------

if page == "Executive Overview":

    st.title("Executive Overview")

    st.caption(
        "Platform-wide performance across all bookings."
    )

    kpi = load_data(
        """
        SELECT *
        FROM gold.executive_kpis
        """
    ).iloc[0]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Bookings",
        f"{int(kpi['total_bookings']):,}"
    )

    col2.metric(
        "Completed Bookings",
        f"{int(kpi['completed_bookings']):,}"
    )

    col3.metric(
        "Completed Booking Value",
        format_inr(kpi["completed_booking_value"])
    )

    col4.metric(
        "Cancellation Rate",
        format_percentage(
            kpi["cancelled_bookings"],
            kpi["total_bookings"]
        )
    )

    col5, col6, col7, col8 = st.columns(4)

    col5.metric(
        "Booked Properties",
        f"{int(kpi['booked_properties']):,}"
    )

    col6.metric(
        "Booking Guests",
        f"{int(kpi['booking_guests']):,}"
    )

    col7.metric(
        "Average Rating",
        f"{kpi['average_rating']:.2f} / 5"
        if pd.notna(kpi["average_rating"])
        else "N/A"
    )

    col8.metric(
        "Support Tickets",
        f"{int(kpi['total_support_tickets']):,}"
    )

    st.divider()

    monthly = load_data(
        """
        SELECT *
        FROM gold.monthly_booking_trends
        ORDER BY booking_month
        """
    )

    st.subheader("Monthly Booking Trends")

    fig = px.line(
        monthly,
        x="booking_month",
        y=[
            "total_bookings",
            "completed_bookings",
            "cancelled_bookings"
        ],
        markers=True,
        labels={
            "booking_month": "Month",
            "value": "Bookings",
            "variable": "Booking category"
        }
    )

    st.plotly_chart(fig, width="stretch")

    left, right = st.columns(2)

    with left:

        st.subheader("Booking Status Distribution")

        status = pd.DataFrame({
            "status": [
                "Completed",
                "Confirmed",
                "Cancelled"
            ],
            "bookings": [
                int(kpi["completed_bookings"]),
                int(kpi["confirmed_bookings"]),
                int(kpi["cancelled_bookings"])
            ]
        })

        fig = px.pie(
            status,
            names="status",
            values="bookings",
            hole=0.55
        )

        st.plotly_chart(fig, width="stretch")

    with right:

        st.subheader("Top Cities by Booking Value")

        cities = load_data(
            """
            SELECT city, completed_booking_value
            FROM gold.city_performance
            ORDER BY completed_booking_value DESC
            LIMIT 10
            """
        )

        fig = px.bar(
            cities,
            x="completed_booking_value",
            y="city",
            orientation="h",
            labels={
                "completed_booking_value": "Value (INR)",
                "city": "City"
            }
        )

        fig.update_yaxes(
            categoryorder="total ascending"
        )

        st.plotly_chart(fig, width="stretch")

    st.caption(
        "Completed booking value and paid transaction "
        "amount are different measures."
    )

    st.metric(
        "Paid Transaction Amount",
        format_inr(kpi["paid_amount"])
    )


# --------------------------------------------------
# Booking Analytics
# --------------------------------------------------

elif page == "Booking Analytics":

    st.title("Booking Analytics")

    bookings = load_data(
        """
        SELECT
            booking_id,
            booking_date,
            booking_status,
            total_amount,
            property_city,
            nights,
            guest_count
        FROM dbt.mart_booking_summary
        """
    )

    cities = sorted(
        bookings["property_city"].dropna().unique()
    )

    selected_city = st.sidebar.selectbox(
        "Property City",
        ["All Cities"] + cities
    )

    if selected_city != "All Cities":
        bookings = bookings[
            bookings["property_city"] == selected_city
        ]

    statuses = sorted(
        bookings["booking_status"].dropna().unique()
    )

    selected_status = st.sidebar.multiselect(
        "Booking Status",
        statuses,
        default=statuses
    )

    bookings = bookings[
        bookings["booking_status"].isin(selected_status)
    ]

    if bookings.empty:
        st.warning("No bookings match the selected filters.")
        st.stop()

    completed = bookings[
        bookings["booking_status"] == "Completed"
    ]

    cancelled = bookings[
        bookings["booking_status"] == "Cancelled"
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Filtered Bookings",
        f"{len(bookings):,}"
    )

    col2.metric(
        "Completed Booking Value",
        format_inr(completed["total_amount"].sum())
    )

    col3.metric(
        "Cancellation Rate",
        format_percentage(
            len(cancelled),
            len(bookings)
        )
    )

    bookings = bookings.copy()

    bookings["booking_month"] = (
        pd.to_datetime(bookings["booking_date"])
        .dt.to_period("M")
        .dt.to_timestamp()
    )

    trend = (
        bookings.groupby(
            ["booking_month", "booking_status"]
        )
        .size()
        .reset_index(name="bookings")
    )

    st.subheader("Monthly Bookings by Status")

    fig = px.bar(
        trend,
        x="booking_month",
        y="bookings",
        color="booking_status",
        barmode="stack"
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Booking Records")

    st.dataframe(
        bookings.head(500),
        width="stretch",
        hide_index=True
    )


# --------------------------------------------------
# City Analytics
# --------------------------------------------------

elif page == "City Analytics":

    st.title("City Analytics")

    cities = load_data(
        """
        SELECT *
        FROM gold.city_performance
        ORDER BY completed_booking_value DESC
        """
    )

    if cities.empty:
        st.warning("No city performance data available.")
        st.stop()

    col1, col2 = st.columns(2)

    col1.metric(
        "Cities",
        len(cities)
    )

    col2.metric(
        "Highest Value City",
        cities.iloc[0]["city"]
    )

    st.subheader("Completed Booking Value by City")

    fig = px.bar(
        cities,
        x="city",
        y="completed_booking_value",
        labels={
            "city": "City",
            "completed_booking_value": "Value (INR)"
        }
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Booking Volume by City")

    fig = px.bar(
        cities,
        x="city",
        y=[
            "completed_bookings",
            "cancelled_bookings"
        ],
        barmode="group"
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("City Performance Table")

    st.dataframe(
        cities,
        width="stretch",
        hide_index=True
    )


# --------------------------------------------------
# Property Analytics
# --------------------------------------------------

elif page == "Property Analytics":

    st.title("Property Analytics")

    properties = load_data(
        """
        SELECT *
        FROM gold.property_performance
        """
    )

    city_options = sorted(
        properties["city"].dropna().unique()
    )

    selected_city = st.sidebar.selectbox(
        "Property City",
        ["All Cities"] + city_options
    )

    if selected_city != "All Cities":
        properties = properties[
            properties["city"] == selected_city
        ]

    if properties.empty:
        st.warning("No matching properties.")
        st.stop()

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Properties",
        f"{len(properties):,}"
    )

    col2.metric(
        "Completed Bookings",
        f"{int(properties['completed_bookings'].sum()):,}"
    )

    col3.metric(
        "Completed Booking Value",
        format_inr(
            properties["completed_booking_value"].sum()
        )
    )

    st.subheader("Top 10 Properties by Booking Value")

    top_properties = (
        properties.nlargest(
            10,
            "completed_booking_value"
        )
    )

    fig = px.bar(
        top_properties,
        x="completed_booking_value",
        y="property_name",
        color="property_type",
        orientation="h",
        hover_data=["city", "property_id"]
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Property Type Performance")

    type_summary = (
        properties.groupby("property_type")
        .agg(
            total_bookings=("total_bookings", "sum"),
            completed_booking_value=(
                "completed_booking_value", "sum"
            )
        )
        .reset_index()
    )

    fig = px.pie(
        type_summary,
        names="property_type",
        values="total_bookings",
        hole=0.45
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Property Performance Table")

    st.dataframe(
        properties.sort_values(
            "completed_booking_value",
            ascending=False
        ),
        width="stretch",
        hide_index=True
    )


# --------------------------------------------------
# Payment Analytics
# --------------------------------------------------

elif page == "Payment Analytics":

    st.title("Payment Analytics")

    payments = load_data(
        """
        SELECT *
        FROM gold.payment_performance
        """
    )

    if payments.empty:
        st.warning("No payment performance data available.")
        st.stop()

    total = payments["total_transactions"].sum()
    paid = payments["paid_transactions"].sum()
    failed = payments["failed_transactions"].sum()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Transactions",
        f"{int(total):,}"
    )

    col2.metric(
        "Paid Transactions",
        f"{int(paid):,}"
    )

    col3.metric(
        "Failed Transactions",
        f"{int(failed):,}"
    )

    col4.metric(
        "Payment Success Rate",
        format_percentage(paid, total)
    )

    st.metric(
        "Paid Amount",
        format_inr(payments["paid_amount"].sum())
    )

    st.subheader("Payment Status by Method")

    fig = px.bar(
        payments,
        x="payment_method",
        y=[
            "paid_transactions",
            "pending_transactions",
            "failed_transactions",
            "refunded_transactions"
        ],
        barmode="stack"
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Payment Performance Table")

    st.dataframe(
        payments,
        width="stretch",
        hide_index=True
    )


# --------------------------------------------------
# Support Analytics
# --------------------------------------------------

elif page == "Support Analytics":

    st.title("Support Analytics")

    support = load_data(
        """
        SELECT *
        FROM dbt.mart_support_analytics
        """
    )

    priorities = sorted(
        support["priority"].dropna().unique()
    )

    selected_priority = st.sidebar.multiselect(
        "Ticket Priority",
        priorities,
        default=priorities
    )

    support = support[
        support["priority"].isin(selected_priority)
    ]

    if support.empty:
        st.warning("No matching support tickets.")
        st.stop()

    total_tickets = support["ticket_count"].sum()

    col1, col2 = st.columns(2)

    col1.metric(
        "Support Tickets",
        f"{int(total_tickets):,}"
    )

    col2.metric(
        "Issue Types",
        support["issue_type"].nunique()
    )

    issues = (
        support.groupby("issue_type")["ticket_count"]
        .sum()
        .reset_index()
        .sort_values("ticket_count", ascending=False)
    )

    st.subheader("Tickets by Issue Type")

    fig = px.bar(
        issues,
        x="issue_type",
        y="ticket_count"
    )

    st.plotly_chart(fig, width="stretch")

    priority_summary = (
        support.groupby("priority")["ticket_count"]
        .sum()
        .reset_index()
    )

    st.subheader("Ticket Priority Distribution")

    fig = px.pie(
        priority_summary,
        names="priority",
        values="ticket_count",
        hole=0.5
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Support Performance Details")

    st.dataframe(
        support,
        width="stretch",
        hide_index=True
    )


# --------------------------------------------------
# Guest Support Copilot
# --------------------------------------------------


elif page == "Guest Support Copilot":

    st.title("StayWise Guest Support Copilot")

    st.caption(
        "AI-powered guest assistance using policy documents "
        "and the StayWise DuckDB warehouse."
    )

    st.warning(
        "DEMO ENVIRONMENT: This project uses synthetic guest "
        "and booking records. Selecting a demo booking is not "
        "real guest authentication. Do not use this workflow "
        "to access real customer information."
    )

    st.subheader("Guest Assistance")

    st.info(
        "Policy questions can be asked without a booking reference. "
        "Select a synthetic demo booking for booking or payment lookups."
    )

    # Load demo bookings
    try:
        demo_bookings = load_data(
            """
            SELECT booking_id, guest_id
            FROM silver.bookings
            ORDER BY booking_id
            LIMIT 100
            """
        )

    except Exception as exc:
        st.error(f"Could not load demo bookings: {exc}")
        st.stop()

    booking_map = dict(
        zip(
            demo_bookings["booking_id"].astype(str),
            demo_bookings["guest_id"].astype(str)
        )
    )

    booking_options = (
        ["No booking context"] + list(booking_map.keys())
    )

    # Conversation state
    if "support_messages" not in st.session_state:
        st.session_state.support_messages = []

    # Booking selector OUTSIDE the form
    default_index = 1 if len(booking_options) > 1 else 0

    selected_booking = st.selectbox(
        "Demo booking reference",
        booking_options,
        index=default_index,
        key="support_booking_selector"
    )

    # Display selected booking and mapped guest
    if selected_booking != "No booking context":
        selected_guest = booking_map.get(selected_booking)

        st.success(f"Selected booking: {selected_booking}")
        st.caption(f"Mapped synthetic guest ID: {selected_guest}")

    else:
        selected_guest = None
        st.info("No booking selected. Policy questions will still work.")

    # Question input OUTSIDE the form
    question = st.text_area(
        "How can I help you?",
        placeholder=(
            "Examples:\n"
            "What is the cancellation policy?\n"
            "How do refunds work?\n"
            "What is my booking status?\n"
            "What is my payment status?\n"
            "My payment failed. What should I do?\n"
            "What is the check-in policy?"
        ),
        height=130,
        key="support_question_input"
    )

    # Submit button
    if st.button(
        "Ask StayWise Copilot",
        type="primary",
        width="stretch",
        key="support_submit_button"
    ):

        if not question.strip():
            st.warning("Please enter a question.")

        else:
            booking_id = None
            demo_guest_id = None

            if selected_booking != "No booking context":
                booking_id = selected_booking
                demo_guest_id = booking_map.get(selected_booking)

            try:
                agent = get_support_agent()

                response = agent.respond(
                    question=question,
                    booking_id=booking_id,
                    verified_guest_id=demo_guest_id
                )

                st.session_state.support_messages.append({
                    "question": question,
                    "response": response
                })

                st.rerun()

            except Exception as exc:
                st.error(
                    f"Unable to process your question: {exc}"
                )

    # Display conversation history
    if st.session_state.support_messages:

        st.divider()
        st.subheader("Conversation")

        for message in st.session_state.support_messages:

            with st.chat_message("user"):
                st.write(message["question"])

            response = message["response"]

            with st.chat_message("assistant"):

                st.caption(
                    f"Detected intent: {response['intent']}"
                )

                st.markdown(response["answer"])

                if response["escalation"]:
                    st.warning(
                        "This request requires additional "
                        "guest support or human assistance."
                    )

                if response["data"] is not None:
                    with st.expander(
                        "View structured booking/payment data"
                    ):
                        st.json(response["data"])

                if response["sources"]:
                    with st.expander(
                        "View supporting evidence and sources"
                    ):
                        st.dataframe(
                            pd.DataFrame(response["sources"]),
                            width="stretch",
                            hide_index=True
                        )

        if st.button(
            "Clear conversation",
            key="clear_support_conversation"
        ):
            st.session_state.support_messages = []
            st.rerun()

# About Project
# --------------------------------------------------

elif page == "About Project":

    st.title("About StayWise")

    st.markdown(
        """
        StayWise is a vacation rental analytics
        and guest support platform built using
        a local AI Data Engineering architecture.

        ### Technology stack

        - Python
        - DuckDB
        - dbt
        - Streamlit
        - Plotly
        - FAISS
        - Sentence Transformers
        - Pytest

        ### Data architecture

        - Bronze: Raw ingested data
        - Silver: Validated and cleaned data
        - Gold: Business analytics
        - dbt: Transformation models and tests

        ### AI components

        - Semantic policy retrieval
        - Vector embeddings
        - Guest support agent
        - Intent detection
        - Evidence-based responses
        - Support escalation

        ### Dataset

        Synthetic vacation rental marketplace
        data covering Indian cities.

        ### Application features

        - Executive analytics dashboard
        - Booking and payment analytics
        - City and property performance
        - Support ticket analytics
        - Policy-based guest support copilot
        - Read-only warehouse lookups
        """
    )
