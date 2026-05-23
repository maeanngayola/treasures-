# 📸 PhotoVault — Django Photo Album Management System

A production-ready photo album management application built with Django, PostgreSQL, and Cloudinary — deployed on Render.

---

## ✨ Features

- **Album Management** — Create, browse, edit, and delete named photo albums
- **Photo Uploads** — Upload images directly to Cloudinary with automatic optimisation
- **Role-Based Access Control (RBAC)** — Strict per-object ownership; staff users have full admin access
- **Class-Based Views (CBVs)** — All CRUD operations implemented with Django's CBV architecture
- **Search & Pagination** — Full-text search across albums with paginated results
- **User Authentication** — Register, login, logout with Django's built-in auth system
- **Production-Safe** — No secrets in code; environment-variable driven configuration
- **Static Files** — Served via WhiteNoise in production (no extra static server needed)

---

## 🏗️ Architecture

```
photo_album/
├── gallery/                  # Main Django app
│   ├── migrations/           # Database schema migrations
│   ├── templates/gallery/    # HTML templates (base + per-view)
│   │   └── auth/             # Login / Register templates
│   ├── admin.py              # Custom ModelAdmin registrations
│   ├── forms.py              # ModelForms (RegisterForm, AlbumForm, PhotoForm)
│   ├── models.py             # Album + Photo models (CloudinaryField)
│   ├── urls.py               # URL patterns
│   └── views.py              # Class-Based Views (CBVs)
├── recipe_project/           # Django project settings package
│   ├── settings.py           # All settings driven by env vars
│   ├── urls.py               # Root URL configuration
│   └── wsgi.py               # WSGI entry point (Gunicorn)
├── .env.example              # Environment variable template (safe to commit)
├── .gitignore
├── build.sh                  # Render build script
├── manage.py
├── README.md
└── requirements.txt
```

---

## 🔐 Role-Based Access Control (RBAC)

| Action                        | Anonymous | Authenticated User | Album Owner | Staff/Admin |
|-------------------------------|:---------:|:-----------------:|:-----------:|:-----------:|
| Browse albums                 | ✅         | ✅                 | ✅           | ✅           |
| View album detail + photos    | ✅         | ✅                 | ✅           | ✅           |
| Create album                  | ❌         | ✅                 | ✅           | ✅           |
| Edit album                    | ❌         | ❌                 | ✅           | ✅           |
| Delete album                  | ❌         | ❌                 | ✅           | ✅           |
| Upload photo to album         | ❌         | ❌                 | ✅           | ✅           |
| Edit / Delete photo           | ❌         | ❌                 | ✅           | ✅           |
| Django Admin panel            | ❌         | ❌                 | ❌           | ✅           |

Ownership is enforced via `OwnerOrStaffMixin(UserPassesTestMixin)` on all mutating CBVs.

---

## 🧱 Class-Based Views

| View Class           | Inherits                                  | Route                              |
|----------------------|-------------------------------------------|------------------------------------|
| `RegisterView`       | `FormView`                                | `/register/`                       |
| `LoginView`          | `FormView`                                | `/login/`                          |
| `LogoutView`         | `View`                                    | `/logout/`                         |
| `AlbumListView`      | `ListView`                                | `/`                                |
| `AlbumDetailView`    | `DetailView`                              | `/albums/<pk>/`                    |
| `AlbumCreateView`    | `LoginRequiredMixin`, `CreateView`        | `/albums/create/`                  |
| `AlbumUpdateView`    | `LoginRequiredMixin`, `OwnerOrStaffMixin`, `UpdateView` | `/albums/<pk>/edit/`   |
| `AlbumDeleteView`    | `LoginRequiredMixin`, `OwnerOrStaffMixin`, `DeleteView` | `/albums/<pk>/delete/` |
| `PhotoCreateView`    | `LoginRequiredMixin`, `CreateView`        | `/albums/<pk>/photos/upload/`      |
| `PhotoUpdateView`    | `LoginRequiredMixin`, `OwnerOrStaffMixin`, `UpdateView` | `/photos/<pk>/edit/`   |
| `PhotoDeleteView`    | `LoginRequiredMixin`, `OwnerOrStaffMixin`, `DeleteView` | `/photos/<pk>/delete/` |

---

## ☁️ Cloud Storage — Cloudinary

All images are stored on **Cloudinary**. No images are saved to the server's local filesystem.

- `CloudinaryField` is used on the `Photo` model
- `django-cloudinary-storage` is configured as the `DEFAULT_FILE_STORAGE` backend
- Images are deleted from Cloudinary when a Photo or Album (cascade) is deleted, using `cloudinary.uploader.destroy(public_id)`

---

## 🚀 Local Development Setup

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/photo-album-django.git
cd photo-album-django
```

### 2. Create and activate a virtual environment
```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
cp .env.example .env
# Edit .env with your Cloudinary credentials and a strong SECRET_KEY
```

For local development you can leave `DATABASE_URL` blank — SQLite will be used automatically.

### 5. Apply migrations and create superuser
```bash
python manage.py migrate
python manage.py createsuperuser
```

### 6. Run the development server
```bash
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

---

## 🌐 Deployment on Render

### Prerequisites
- A [Render](https://render.com) account
- A [Cloudinary](https://cloudinary.com) account (free tier is fine)
- A GitHub repository with this code (without `.env` — it's gitignored)

### Steps

1. **Create a PostgreSQL database** on Render (free tier).  
   Copy the **Internal Database URL** for the next step.

2. **Create a new Web Service** on Render, connected to your GitHub repo.

3. **Configure Build & Start settings:**
   - Build Command: `./build.sh`
   - Start Command: `gunicorn recipe_project.wsgi:application`

4. **Add Environment Variables** in the Render dashboard:

   | Key | Value |
   |-----|-------|
   | `SECRET_KEY` | A long random string |
   | `DEBUG` | `False` |
   | `ALLOWED_HOSTS` | `localhost,127.0.0.1` *(Render hostname auto-added)* |
   | `DATABASE_URL` | Paste from your Render Postgres instance |
   | `CLOUDINARY_CLOUD_NAME` | From Cloudinary dashboard |
   | `CLOUDINARY_API_KEY` | From Cloudinary dashboard |
   | `CLOUDINARY_API_SECRET` | From Cloudinary dashboard |
   | `DJANGO_SUPERUSER_USERNAME` | `admin` |
   | `DJANGO_SUPERUSER_EMAIL` | `admin@yourdomain.com` |
   | `DJANGO_SUPERUSER_PASSWORD` | A strong password |

5. **Deploy.** Render will run `build.sh` automatically on each push.

---

## 🔑 Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | Yes | Django secret key — keep private |
| `DEBUG` | Yes | `True` for dev, `False` for production |
| `ALLOWED_HOSTS` | Yes | Comma-separated list of allowed hostnames |
| `DATABASE_URL` | Production | PostgreSQL connection string (omit for SQLite) |
| `CLOUDINARY_CLOUD_NAME` | Yes | Cloudinary cloud name |
| `CLOUDINARY_API_KEY` | Yes | Cloudinary API key |
| `CLOUDINARY_API_SECRET` | Yes | Cloudinary API secret |
| `DJANGO_SUPERUSER_USERNAME` | Optional | Auto-creates admin user on deploy |
| `DJANGO_SUPERUSER_EMAIL` | Optional | Email for auto-created admin |
| `DJANGO_SUPERUSER_PASSWORD` | Optional | Password for auto-created admin |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Framework | Django 5.1 |
| Language | Python 3.12 |
| Database | PostgreSQL (Render) / SQLite (local dev) |
| Media Storage | Cloudinary |
| Static Files | WhiteNoise |
| Web Server | Gunicorn |
| Hosting | Render |

---

## 📄 License

MIT License — see `LICENSE` for details.
