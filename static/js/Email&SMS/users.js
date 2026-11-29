const db = require('./database');

function get_users_id() {
    return db.prepare(`
        SELECT id, first_name, email, phone, guardian_email, password_hash, created_by
        FROM users
        `).all();

};

function get_user_info(id) {
    return db.prepare(`
        SELECT id, first_name, email, phone, guardian_email, password_hash, created_by
        FROM users
        WHERE id = ?
        `).get(id);
};

module.exports = {
    get_users_id,
    get_user_info
};