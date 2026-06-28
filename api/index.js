const express = require('express');
const cookieParser = require('cookie-parser');
const crypto = require('crypto');
const path = require('path');
const app = express();

// Konfigurasi agar server bisa membaca data dari form input login
app.use(express.urlencoded({ extended: true }));
app.use(express.json());
app.use(cookieParser());

// Kunci rahasia buat menandatangani token sesi (signed cookie, tidak disimpan di memory server)
const SESSION_SECRET = 'kunci_rahasia_kelompok_3';

// Dummy Akun Pengguna untuk Autentikasi
const AKUN_USER = {
    username: 'tiga',
    password: 'kelompok3'
};

// Buat token sesi sederhana: signature HMAC dari username, supaya tidak butuh
// penyimpanan sesi di server (penting karena Vercel itu serverless/stateless).
function buatToken(username) {
    const hmac = crypto.createHmac('sha256', SESSION_SECRET);
    hmac.update(username);
    const signature = hmac.digest('hex');
    return `${username}.${signature}`;
}

function tokenValid(token) {
    if (!token) return false;
    const [username, signature] = token.split('.');
    if (!username || !signature) return false;
    const expected = buatToken(username).split('.')[1];
    return signature === expected && username === AKUN_USER.username;
}

// Fungsi Proteksi Jembatan (Middleware) agar dashboard aman dari akses ilegal
function cekSudahLogin(req, res, next) {
    const token = req.cookies.session_token;
    if (tokenValid(token)) {
        next(); // Jika sudah login, izinkan lanjut ke dashboard
    } else {
        res.redirect('/login'); // Jika belum login, tendang kembali ke halaman login
    }
}

// Konfigurasi static folder public agar naik 1 tingkat ke folder utama
app.use(express.static(path.join(__dirname, '../public')));

// RUTE-RUTE HALAMAN WEB (Mengarah ke folder public di luar folder api)

// 0. Root: arahkan ke dashboard kalau sudah login, kalau belum ke login
app.get('/', (req, res) => {
    const token = req.cookies.session_token;
    if (tokenValid(token)) {
        res.redirect('/dashboard');
    } else {
        res.redirect('/login');
    }
});

// 1. Jalur Halaman Login
app.get('/login', (req, res) => {
    res.sendFile(path.join(__dirname, '../public/login.html'));
});

// 2. Jalur Halaman Dashboard (Dilindungi oleh fungsi proteksi cekSudahLogin)
app.get('/dashboard', cekSudahLogin, (req, res) => {
    res.sendFile(path.join(__dirname, '../public/dashboard.html'));
});

// 3. Jalur Logika Proses Pengecekan Login saat tombol Masuk ditekan
app.post('/api/proses-login', (req, res) => {
    const { username, password } = req.body;
    if (username === AKUN_USER.username && password === AKUN_USER.password) {
        const token = buatToken(username);
        res.cookie('session_token', token, {
            httpOnly: true,
            secure: true,
            sameSite: 'lax',
            maxAge: 600000 // 10 menit
        });
        return res.json({ success: true, message: 'Login berhasil!' });
    }
    res.json({ success: false, message: 'Kombinasi Username & Password Salah!' });
});

// 4. Jalur Logout Sistem (Menghapus cookie sesi)
app.get('/logout', (req, res) => {
    res.clearCookie('session_token');
    res.redirect('/login');
});

module.exports = app;
