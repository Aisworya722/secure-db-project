import os

import psycopg
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from psycopg.rows import dict_row

load_dotenv(override=True)

app = Flask(__name__)


def get_database_connection():
    return psycopg.connect(
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        row_factory=dict_row,
    )


@app.get("/")
def home():
    return jsonify(
        message="Secure database application is running"
    )


@app.get("/employees/<int:employee_id>")
def get_employee(employee_id):
    try:
        with get_database_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        employee_id,
                        display_name,
                        department,
                        work_email
                    FROM employees
                    WHERE employee_id = %s
                    """,
                    (employee_id,),
                )

                employee = cursor.fetchone()

        if employee is None:
            return jsonify(error="Employee not found"), 404

        return jsonify(employee)

    except psycopg.Error:
        app.logger.exception("Database query failed")
        return jsonify(error="Database operation failed"), 500


@app.post("/employees")
def create_employee():
    data = request.get_json(silent=True)

    if not data:
        return jsonify(error="JSON body is required"), 400

    display_name = data.get("display_name")
    department = data.get("department")
    work_email = data.get("work_email")

    if not all([display_name, department, work_email]):
        return jsonify(error="All fields are required"), 400

    try:
        with get_database_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO employees (
                        display_name,
                        department,
                        work_email
                    )
                    VALUES (%s, %s, %s)
                    RETURNING
                        employee_id,
                        display_name,
                        department,
                        work_email
                    """,
                    (
                        display_name,
                        department,
                        work_email,
                    ),
                )

                employee = cursor.fetchone()

        return jsonify(employee), 201

    except psycopg.errors.UniqueViolation:
        return jsonify(error="Email already exists"), 409

    except psycopg.Error:
        app.logger.exception("Database insert failed")
        return jsonify(error="Database operation failed"), 500


if __name__ == "__main__":
    app.run(debug=False)