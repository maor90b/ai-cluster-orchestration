const express = require('express');
const axios = require('axios');
const cors = require('cors');

const app = express();
const PORT = 3001; 
const PYTHON_CORE_URL = 'http://localhost:8000';

app.use(cors());
app.use(express.json());

app.get('/api/dashboard', async (req, res) => {
    try {
        const response = await axios.get(`${PYTHON_CORE_URL}/api/nodes`);
        res.json({ source: "NodeJS_BFF", nodes: response.data });
    } catch (error) {
        res.status(502).json({ nodes: [] });
    }
});

app.post('/api/deploy', async (req, res) => {
    try {
        const response = await axios.post(`${PYTHON_CORE_URL}/api/schedule-job`, req.body);
        res.json(response.data);
    } catch (error) {
        res.status(500).json({ error: "Scheduling Failed" });
    }
});

app.listen(PORT, () => {
    console.log(`Node.js BFF running on http://localhost:${PORT}`);
});