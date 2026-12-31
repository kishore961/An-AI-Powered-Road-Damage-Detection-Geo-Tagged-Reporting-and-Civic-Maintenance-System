# RoadCare AI

**AI-Powered Road Damage Detection, Geo-Tagged Reporting and Civic Maintenance System**

A full-stack smart-city web application that enables citizens to report potholes, cracks, and road surface defects with real GPS coordinates and AI-assisted detection, while giving municipal administrators verification, maintenance tracking, audit logging, and analytics tools.

---

# 🚧 RoadCare AI

## 🛠️ Technologies Used
- **Frontend:** React 18, Vite, HTML, CSS, Bootstrap 5, JavaScript
- **Backend:** Python, FastAPI
- **Database:** PostgreSQL
- **AI/ML:** YOLOv8, OpenCV, Scikit-learn
- **Maps & GPS:** OpenStreetMap, Leaflet, GPS Geolocation API
- **Image Storage:** Cloudinary
- **Tools:** VS Code, Git, GitHub

## ✨ Features
- AI-based pothole and road crack detection.
- Upload or capture road images.
- Automatic GPS location detection.
- Interactive map showing damaged road locations.
- Road damage reporting and complaint tracking.
- Damage type and severity classification.
- User and Admin dashboards.
- Maintenance status updates.

## ⚙️ How It Works
1. User registers and logs in.
2. Captures or uploads a road image.
3. GPS captures the geographical location.
4. OpenCV processes the image.
5. YOLOv8 detects road damages.
6. System identifies damage type and severity.
7. User submits a geo-tagged report.
8. Admin reviews reports and manages maintenance.
9. Users track repair progress.

## 📚 What I Learned
- React frontend development.
- Python and FastAPI backend development.
- YOLOv8 object detection.
- Image processing using OpenCV.
- PostgreSQL database integration.
- REST API development and integration.
- JWT authentication.
- GPS and interactive map integration.
- Git and GitHub project management.
- Building real-world AI/ML applications.

## 🚀 How to Run the Project

**Prerequisites:** Python 3.12, Node.js, npm, PostgreSQL and Git.

**1. Clone the repository**
```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd roadcare
```

**2. Start the Backend**
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

**3. Start the Frontend**

Open a new terminal:
```bash
cd frontend
npm install
npm run dev
```

**4. Access the Application**
- Frontend: http://localhost:5173
- Backend: http://127.0.0.1:8000
- API Docs: http://127.0.0.1:8000/docs

**Note:** Configure PostgreSQL credentials and required environment variables before starting the backend. Run the database schema or migrations as required by the project.

## 🎥 Project Demo Video

▶️ [Watch RoadCare AI Demo](YOUR_VIDEO_LINK_HERE)

*Add your project demonstration video link here.*- **Cloudinary:** When credentials are not configured in `backend/.env`, image uploads honestly save to local development fallback storage (`backend/uploads/`) and report `storage_provider: "local"`.
- **GPS:** Coordinates are strictly read from the Browser Geolocation API with user permission. If skipped or denied, `latitude` and `longitude` remain `NULL`.
