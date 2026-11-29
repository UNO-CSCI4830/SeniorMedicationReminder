const Database = require('better-sqlite3');

const db = new Database('../instance/medications.sqlite3');

module.exports = db;