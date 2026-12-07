# Senior Medication Reminder (SMR)
SMR is a secure web application built for CSCI 4830: Intro to Software Engineering. It reminds users when to take their medication through both email and text.
It allows the user to track their past prescriptions and add new ones using a dashboard. 
There is also a way to include notifications for caretakers as well.
## Demo
1. Install Flask
2. Cd to SeniorMedicationReminder
3. Enter secrets for Gmail and Twilio alerts.
4. run **flask --app app
5. Terminal output should give you a local URL. Open to launch server.

## Key features
- **Text/Email Reminders:** Reminders sent to the user via email and phone.
- **Calendar:** A visual aid to help organize multiple prescriptions to create a steady regimen.
- **Medication History:** A medication history backlog to track past scheduled medications.
- **Caretaker Reminders:** Caretakers can also receive reminders and updates via email and phone.
- **User Authentication:** Secure login and registration.
- **Medication Addition Form:** The medication regimen creation form is simple and step-by-step.
- **Scalable Text:** Scalable text built for users who have trouble reading small text.
- **Colorblind Modes:** Colorblind modes for users who have trouble with color blindness.

## Tech Stack
- **Frontend** Vanilla JavaScript, HTML5, CSS
- **Backend/Database:** node.js, SQLite, Flask

## Repository Structure
- `static/CSS`: Styles
- `templates`: HTML
- `static/js`: Application logic
- `templates/index.html`: Main application entry point

## Wiki
[Meeting Notes](https://github.com/UNO-CSCI4830/SeniorMedicationReminder/wiki/Meeting-notes)

## Team 5 Members
- **Beau Beattie**
- **Kevin Hoang**
- **Dor Rin**
- **Ah Kaw Kuh Wah** 
- **Andrew Webster**
- **Jacob Hamon**

## Requirements
- Flask
- tzdata

## License & Course Information
Developed for CSCI 4830: Intro to Software Engineering at the University of Nebraska Omaha. Instructor: Jaydeb Sarker
