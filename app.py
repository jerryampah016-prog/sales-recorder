from flask import Flask, render_template, request, redirect, url_for, session, Response
from database import get_connection, create_table

app = Flask(__name__)
app.secret_key = "sales_system_secret"

create_table()


@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        if username == "admin" and password == "admin123":
            session["user"] = username
            return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():

    if "user" not in session:
        return redirect(url_for("login"))

    conn = get_connection()

    if request.method == "POST":

        product = request.form.get("product", "")
        quantity = int(request.form.get("quantity", 0))
        unit_price = float(request.form.get("unit_price", 0.0))

        total = quantity * unit_price

        conn.execute(
            """
            INSERT INTO sales
            (product_name, quantity, unit_price, total)
            VALUES (?, ?, ?, ?)
            """,
            (product, quantity, unit_price, total)
        )

        conn.commit()

        return redirect(url_for("dashboard"))

    search = request.args.get("search", "")
    filter_date = request.args.get("date", "")

    if search and filter_date:

        sales = conn.execute(
            """
            SELECT * FROM sales
            WHERE product_name LIKE ?
            AND date(sale_date)=?
            ORDER BY id DESC
            """,
            ('%' + search + '%', filter_date)
        ).fetchall()

    elif search:

        sales = conn.execute(
            """
            SELECT * FROM sales
            WHERE product_name LIKE ?
            ORDER BY id DESC
            """,
            ('%' + search + '%',)
        ).fetchall()

    elif filter_date:

        sales = conn.execute(
            """
            SELECT * FROM sales
            WHERE date(sale_date)=?
            ORDER BY id DESC
            """,
            (filter_date,)
        ).fetchall()

    else:

        sales = conn.execute(
            "SELECT * FROM sales ORDER BY id DESC"
        ).fetchall()

    total_sales = len(sales)

    total_products = sum(
        sale["quantity"] for sale in sales
    )

    revenue = sum(
        sale["total"] for sale in sales
    )

    average_sale = revenue / total_sales if total_sales else 0

    product_totals = {}

    for sale in sales:

        name = sale["product_name"]

        if name in product_totals:
            product_totals[name] += sale["quantity"]

        else:
            product_totals[name] = sale["quantity"]

    if product_totals:
        top_product = max(
            product_totals,
            key=product_totals.get
        )

    else:
        top_product = "No Sales"

    conn.close()

    return render_template(
        "index.html",
        sales=sales,
        search=search,
        filter_date=filter_date,
        total_sales=total_sales,
        total_products=total_products,
        revenue=revenue,
        average_sale=average_sale,
        top_product=top_product
    )


@app.route("/delete/<int:id>")
def delete(id):

    if "user" not in session:
        return redirect(url_for("login"))

    conn = get_connection()

    conn.execute(
        "DELETE FROM sales WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("dashboard"))


@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):

    if "user" not in session:
        return redirect(url_for("login"))

    conn = get_connection()

    sale = conn.execute(
        "SELECT * FROM sales WHERE id=?",
        (id,)
    ).fetchone()

    if sale is None:

        conn.close()
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        product = request.form.get("product", "")
        quantity = int(request.form.get("quantity", 0))
        unit_price = float(request.form.get("unit_price", 0.0))

        total = quantity * unit_price

        conn.execute(
            """
            UPDATE sales
            SET product_name=?,
                quantity=?,
                unit_price=?,
                total=?
            WHERE id=?
            """,
            (product, quantity, unit_price, total, id)
        )

        conn.commit()
        conn.close()

        return redirect(url_for("dashboard"))

    conn.close()

    return render_template(
        "edit.html",
        sale=sale
    )


@app.route("/export")
def export():

    if "user" not in session:
        return redirect(url_for("login"))

    conn = get_connection()

    sales = conn.execute(
        "SELECT * FROM sales ORDER BY id DESC"
    ).fetchall()

    conn.close()

    def generate():

        yield "ID,Product,Quantity,Unit Price,Total,Date\n"

        for sale in sales:

            yield (
                f"{sale['id']},"
                f"{sale['product_name']},"
                f"{sale['quantity']},"
                f"{sale['unit_price']},"
                f"{sale['total']},"
                f"{sale['sale_date']}\n"
            )

    return Response(
        generate(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=sales_report.csv"
        }
    )


@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)