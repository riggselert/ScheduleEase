
# ScheduleEase

ScheduleEase is a web-based appointment scheduling application designed to help small businesses manage customer appointments in one convenient location.

## Features

- Online appointment booking
- Business dashboard for viewing appointments
- Edit and delete appointment records
- AI-generated business appointment summaries
- Current weather updates for Auburn, Alabama
- Persistent appointment storage using SQLite

## Technologies Used

- Python
- Flask
- SQLite
- HTML and CSS
- OpenAI API
- WeatherAPI
- Git and GitHub

## Project Structure

```text
ScheduleEase/
├── app.py
├── .env.example
├── .gitignore
├── static/
│   └── css/
│       └── style.css
└── templates/
    ├── base.html
    ├── index.html
    ├── booking.html
    ├── dashboard.html
    └── edit.html
```

## Installation

### 1. Install the required packages

Open a terminal in the project folder and run:

```bash
pip install Flask python-dotenv openai
```

### 2. Configure environment variables

Create a local `.env` file in the main project folder.

Use the `.env.example` file as a guide.

The application requires:

```text
OPENAI_API_KEY=your_openai_api_key
WEATHER_API_KEY=your_weatherapi_key
```

Replace the placeholder values with your actual API keys.

Never upload your actual `.env` file to GitHub.

### 3. Start the application

Run:

```bash
python app.py
```

### 4. Open the application

Visit:

```text
http://127.0.0.1:5511
```

## Database

ScheduleEase uses SQLite to store appointment information, including customer names, contact information, requested services, appointment dates, times, and notes.

Appointment information remains saved between application sessions.

## API Integrations

**OpenAI API:** Generates summaries of scheduled appointments and provides useful business scheduling recommendations.

**WeatherAPI:** Retrieves current weather conditions for Auburn, Alabama, and displays them in the application navigation.

Both integrations are handled through the Flask application. API keys are stored in environment variables rather than directly in the source code.

## Project Purpose

ScheduleEase demonstrates how Python, Flask, database storage, and external API integrations can be combined to create a practical scheduling solution for small businesses.
