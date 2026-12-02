const db = require('./database');

function get_users_id() {
    return db.prepare(`
        SELECT *
        FROM users
        `).all();

};

module.exports = {
    get_users_id
};