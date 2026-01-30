from aiohttp import web
import app.db as database
import os
import tempfile

from app.generator import PDFGenerator

routes = web.RouteTableDef()

BASE_DIR = r"C:\Users\User\Desktop\besttry\pet_aiohttp-orig"


# crud
# post
@routes.post("/tasks")
async def create_task(request):
    data = await request.json()
    user_id = request["user_id"]

    title = data.get("title")
    if not title:
        return web.json_response({"error": "title is empty"}, status=400)

    await database.db.execute(
        "INSERT INTO tasks (title, user_id) VALUES ($1, $2)",
        title, user_id
    )
    return web.json_response({"status": "created"})

# get
@routes.get("/tasks")
async def get_tasks(request):
    user_id = request["user_id"]

    tasks = await database.db.fetch(
        "SELECT * FROM tasks WHERE user_id=$1",
        user_id
    )
    return web.json_response([dict(t) for t in tasks])

# put
@routes.put("/tasks/{id}")
async def update_task(request):
    task_id = int(request.match_info["id"])
    user_id = request["user_id"]

    data = await request.json()
    title = data.get("title")
    completed = data.get("completed")

    if title is None and completed is None:
        return web.json_response({"error": "Nothing to update"}, status=400)

    task = await database.db.fetchrow(
        "SELECT * FROM tasks WHERE id=$1 AND user_id=$2",
        task_id, user_id
    )

    if not task:
        return web.json_response({"error": "Task not found"}, status=404)

    if title is not None:
        await database.db.execute(
            "UPDATE tasks SET title=$1 WHERE id=$2",
            title, task_id
        )

    if completed is not None:
        await database.db.execute(
            "UPDATE tasks SET completed=$1 WHERE id=$2",
            completed, task_id
        )

    return web.json_response({"status": "updated"})

# delete
@routes.delete("/tasks/{id}")
async def delete_task(request):
    task_id = int(request.match_info["id"])

    await database.db.execute(
        "DELETE FROM tasks WHERE id=$1",
        task_id
    )
    return web.json_response({"status": "deleted"})


# pdf generator

@routes.post("/tasks/upload/excel")
async def upload_excel_and_generate_pdf(request):
    if not request.content_type.startswith("multipart/"):
        return web.json_response(
            {"error": "Content-Type must be multipart/form-data"},
            status=400,
        )

    reader = await request.multipart()
    field = await reader.next()

    if not field or field.name != "file":
        return web.json_response({"error": "no file"}, status=400)

    filename = field.filename
    if not filename.endswith((".xlsx", ".xls")):
        return web.json_response({"error": "not excel format"}, status=400)

    excel_bytes = await field.read()

    with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp_excel:
        tmp_excel.write(excel_bytes)
        excel_path = tmp_excel.name

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_pdf:
        pdf_path = tmp_pdf.name

    try:
        logo_path = os.path.join(BASE_DIR, "app", "logo.png")
        profile_path = os.path.join(BASE_DIR, "app", "profile.jpg")
        font_path = os.path.join(BASE_DIR, "app", "DejaVuSans.ttf")

        if not os.path.exists(logo_path):
            return web.json_response({"error": "logo.png not found"}, status=500)
        if not os.path.exists(profile_path):
            return web.json_response({"error": "profile.jpg not found"}, status=500)
        if not os.path.exists(font_path):
            return web.json_response({"error": "DejaVuSans.ttf not found"}, status=500)

        generator = PDFGenerator(
            logo_path=logo_path,
            profile_picture_path=profile_path,
            font_path=font_path,
            wkhtmltopdf_path=r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe",
        )

        # generator
    
        generator.excel_to_pdf(excel_path, pdf_path)

        with open(pdf_path, "rb") as f:
            pdf_data = f.read()

        return web.Response(
            body=pdf_data,
            content_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="{filename.rsplit(".", 1)[0]}.pdf"'
                )
            },
        )

    except Exception as e:
        return web.json_response(
            {"error": f"PDF generating failed: {str(e)}"},
            status=500,
        )

    finally:
        if os.path.exists(excel_path):
            os.unlink(excel_path)
        if os.path.exists(pdf_path):
            os.unlink(pdf_path)

