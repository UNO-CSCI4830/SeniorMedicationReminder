const path = require('path')
const Database = require('better-sqlite3');

const dbPath = path.resolve(__dirname, 
    '../../../instance/medications.sqlite3'
    );

//   '../../../../SeniorMedicationReminder/instance/medications.sqlite3'

console.log("Database location:", dbPath);

const db = new Database(dbPath);

module.exports = db;