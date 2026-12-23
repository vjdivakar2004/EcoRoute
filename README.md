# EcoRoute – AI-Powered Route Optimization for Sustainable Delivery

**Sustainable Delivery Intelligence**

## Project Overview

EcoRoute is a Python-based delivery route optimization application developed to minimize delivery distance, fuel consumption, transportation costs and carbon dioxide (CO₂) emissions.

The system uses geographical distance calculations and Google OR-Tools to optimize delivery routes. It provides an interactive dashboard for delivery management, route comparison, sustainability analytics and administrative operations.

## Objectives

- Optimize delivery routes to reduce total travel distance.
- Minimize estimated fuel consumption and transportation costs.
- Reduce estimated CO₂ emissions.
- Visualize baseline and optimized delivery routes.
- Manage delivery datasets and vehicle information.
- Provide sustainability analytics and downloadable reports.
- Support secure user authentication and administrator management.

## Technologies Used

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Frontend / UI | Streamlit |
| Database | MySQL |
| Data Processing | Pandas, NumPy |
| Route Optimization | Google OR-Tools |
| Geographical Calculations | Geopy (Haversine) |
| Map Visualization | Folium, Streamlit-Folium |
| Data Visualization | Streamlit Charts |
| Authentication | Python, Bcrypt |
| Report Generation | Python |

## Main Modules

1. **User Authentication:** Login, password management and role-based access for operations users and administrators.
2. **Dashboard:** Displays delivery and operational information.
3. **Delivery Management:** Upload, validate and manage delivery datasets.
4. **Route Optimization:** Generates baseline and optimized delivery routes using Google OR-Tools.
5. **Interactive Map:** Displays baseline and optimized routes geographically.
6. **Sustainability Analytics:** Compares distance, fuel consumption, estimated CO₂ emissions and transportation costs.
7. **Reports:** Generates downloadable reports containing route and sustainability results.
8. **Fleet Management:** Manages vehicle information and fuel-efficiency specifications.
9. **User Management:** Allows administrators to manage application users.
10. **Access Request Management:** Handles new user access requests and administrator notifications.
11. **Activity Log:** Maintains records of application activities.
12. **System Settings:** Manages configurable operational and sustainability parameters.

## Route Optimization Workflow

1. User logs into the EcoRoute application.
2. Delivery locations are uploaded through a CSV file or selected from stored MySQL datasets.
3. The system validates delivery information and geographical coordinates.
4. Geographical distances are calculated using the Haversine method.
5. A baseline delivery route is generated.
6. Google OR-Tools is used to optimize the delivery route.
7. Baseline and optimized routes are compared.
8. Fuel consumption, estimated CO₂ emissions and transportation costs are calculated.
9. Results are displayed through interactive maps, dashboards and reports.

## Project Structure

- `app.py` – Main application entry point.
- `auth/` – Authentication functionality.
- `pages/` – Application pages and modules.
- `database/` – MySQL database connection and SQL schema.
- `routing/` – Route generation and optimization algorithms.
- `mapping/` – Interactive map generation.
- `sustainability/` – Fuel, cost and emission calculations.
- `analytics/` – Analytics and performance metrics.
- `data_processing/` – Dataset processing and validation.
- `services/` – Password and email services.
- `reports/` – Report generation.
- `ui/` – Application styling and layout.
- `config/` – Application configuration.
- `data/` – Sample delivery datasets.
- `tests/` – Unit tests.
- `tools/` – Supporting utility scripts.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/EcoRoute.git
cd EcoRoute
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file using `.env.example` as a template.

Configure the following:

- MySQL database host, port, database name and credentials.
- SMTP settings for optional email notifications.
- Application URL.

Do not upload your `.env` file to GitHub.

### 5. Configure MySQL

- Install and start MySQL.
- Execute `database/schema.sql` to create the required database and tables.
- Configure the database credentials in `.env`.

### 6. Run the application

```bash
streamlit run app.py
```

The application will open in your browser.

## Sample Dataset

The project includes a sample Bengaluru delivery dataset.

Required CSV columns:

`delivery_id, location_name, address, latitude, longitude`

Additional optional columns include city, state, pincode, package weight, priority and delivery status.

## Testing

The project includes test modules covering:

- Route optimization.
- Optimization objectives.
- Fuel and emission calculations.
- Baseline and optimized route comparison.

## Methodology and Limitations

The application uses Haversine geographical distance calculations rather than actual road-network distances.

Fuel consumption and CO₂ emissions are estimates based on configurable vehicle and emission assumptions. The current optimization does not account for live traffic conditions or real-time road restrictions.

## Future Scope

- Integration with real-time traffic information.
- Road-network-based route optimization.
- GPS-based vehicle tracking.
- Support for multiple delivery vehicles and advanced fleet optimization.
- Integration with additional sustainability metrics.

## Project Information

**Project Name:** EcoRoute – AI-Powered Route Optimization for Sustainable Delivery

**Project Type:** MCA Major Project

**Domain:** Artificial Intelligence, Route Optimization and Sustainable Transportation

**Application Framework:** Python Streamlit

**Database:** MySQL

---

*EcoRoute – Sustainable Delivery Intelligence*  
*Optimizing Delivery Routes for a Greener Future.*