// Vulnerable: Express route handler without authentication middleware
const express = require('express');
const app = express();

// Flawed: Sensitive administrative state-changing endpoint exposed publicly
app.post('/api/admin/purge-cache', (req, res) => {
    res.json({
        purged: true,
        db_connections: 42
    });
});

app.listen(3000);
