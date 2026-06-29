from flask import Flask, render_template, request, redirect, url_for, session, flash
import pandas as pd
import joblib
import os
import re
from wordcloud import WordCloud
from collections import Counter

# NLP
import nltk
from nltk.corpus import stopwords
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory

# ======================
# DOWNLOAD STOPWORDS (AMAN)
# ======================
try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')

app = Flask(__name__)
app.secret_key = 'secretkey123'

app.config.update(
    SESSION_COOKIE_SAMESITE="None",
    SESSION_COOKIE_SECURE=True
)

# ======================
# LOAD MODEL & VECTORIZER
# ======================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

model_path = os.path.join(BASE_DIR, 'model', 'mnb_trasa_model.joblib')
vectorizer_path = os.path.join(BASE_DIR, 'model', 'tfidf_vectorizer.joblib')

model = joblib.load(model_path)
vectorizer = joblib.load(vectorizer_path)

# ======================
# PREPROCESSING (SAMA COLAB)
# ======================
indo_stopwords = set(stopwords.words('indonesian') + ['yg','ga','gak','tdk','td','nya'])

factory = StemmerFactory()
stemmer = factory.create_stemmer()

def preprocess(text):
    text = text.lower()

    # cleaning
    text = re.sub(r'http\S+|www\S+', ' ', text)
    text = re.sub(r'@\w+', ' ', text)
    text = re.sub(r'[^a-z\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()

    # tokenizing
    tokens = text.split()

    # stopword removal
    tokens = [word for word in tokens if word not in indo_stopwords and len(word) > 1]

    # stemming
    tokens = [stemmer.stem(word) for word in tokens]

    return " ".join(tokens)

# ======================
# LOGIN
# ======================
@app.route('/', methods=['GET', 'POST'])
def login():

    print("METHOD =", request.method)

    if request.method == 'POST':

        username = request.form.get('username')
        password = request.form.get('password')

        print(username, password)

        if username == 'admin' and password == 'admin':
            print("LOGIN BERHASIL")
            session['login'] = True
            return redirect(url_for('scraping'))
        else:
            print("LOGIN GAGAL")
            flash('Login gagal!')

    return render_template('login.html')

@app.route('/scraping')
def scraping():

    if 'login' not in session:
        return redirect(url_for('login'))

    jumlah_data = session.get('jumlah_data', 0)

    return render_template(
        'scraping.html',
        jumlah_data=jumlah_data
    )
#SCRAPING#
@app.route('/mulai_scraping', methods=['POST'])
def mulai_scraping():

    if 'login' not in session:
        return redirect(url_for('login'))

    try:

        file_csv = os.path.join(
            BASE_DIR,
            'model',
            'tamanrakyat.csv'
        )

        df = pd.read_csv(file_csv)

        jumlah_data = len(df)

        session['jumlah_data'] = jumlah_data
        session['data_loaded'] = True
        session['scraping_done'] = True

        flash(f'{jumlah_data} data ulasan berhasil dimuat.')

        return redirect(url_for('scraping'))

    except Exception as e:

        flash(f'Gagal memuat data: {str(e)}')

        return redirect(url_for('scraping'))

#PREPROCESSING#
@app.route('/preprocessing')
def preprocessing():

    if 'login' not in session:
        return redirect(url_for('login'))

    if not session.get('data_loaded'):
        return redirect(url_for('scraping'))

    return render_template(
        'preprocessing.html',
        selesai=session.get('preprocessing_done', False),
        jumlah_awal=session.get('jumlah_awal', 0),
        jumlah_akhir=session.get('jumlah_akhir', 0),
        contoh=[session.get('contoh_preprocessing', {})]
    )
@app.route('/mulai_preprocessing', methods=['POST'])
def mulai_preprocessing():

    if 'login' not in session:
        return redirect(url_for('login'))

    file_csv = os.path.join(
        BASE_DIR,
        'model',
        'tamanrakyat.csv'
    )

    df = pd.read_csv(file_csv)

    df.iloc[:, 0] = df.iloc[:, 0].fillna('').astype(str)

    hasil_preprocessing = []
    contoh = []

    for i, text in enumerate(df.iloc[:, 0]):

        asli = str(text)

        # CLEANING
        cleaning = re.sub(r'http\S+|www\S+', ' ', asli)
        cleaning = re.sub(r'@\w+', ' ', cleaning)
        cleaning = re.sub(r'[^a-zA-Z\s]', ' ', cleaning)
        cleaning = re.sub(r'\s+', ' ', cleaning).strip()

        # CASE FOLDING
        case_folding = cleaning.lower()

        # TOKENIZING
        tokens = case_folding.split()

        # STOPWORD REMOVAL
        stopword = [
            word
            for word in tokens
            if word not in indo_stopwords
        ]

        # STEMMING
        stemming = [
            stemmer.stem(word)
            for word in stopword
        ]

        hasil_akhir = " ".join(stemming)

        hasil_preprocessing.append(hasil_akhir)

        # Ambil hanya 1 contoh untuk ditampilkan
        if i == 0:
            contoh.append({
                'asli': asli,
                'cleaning': cleaning,
                'case_folding': case_folding,
                'tokenizing': tokens,
                'stopword': stopword,
                'stemming': stemming,
                'hasil': hasil_akhir
            })
    session['contoh_preprocessing'] = contoh[0]
    df['preprocessing'] = hasil_preprocessing

    # hapus data kosong
    df = df[
        df['preprocessing'].str.strip() != ''
    ]
    file_hasil = os.path.join(
    BASE_DIR,
    'model',
    'hasil_preprocessing.csv'
    )

    df.to_csv(
        file_hasil,
        index=False
    )

    jumlah_awal = len(hasil_preprocessing)
    jumlah_akhir = len(df)

    session['preprocessing_done'] = True
    session['jumlah_awal'] = jumlah_awal
    session['jumlah_akhir'] = jumlah_akhir
    
    return render_template(
        'preprocessing.html',
        selesai=True,
        jumlah_awal=jumlah_awal,
        jumlah_akhir=jumlah_akhir,
        contoh=contoh
    )
# ======================
# DASHBOARD
# ======================
@app.route('/dashboard')
def dashboard():

    if 'login' not in session:
        return redirect(url_for('login'))

    if not session.get('preprocessing_done'):
        flash('Silakan lakukan prapemrosesan data terlebih dahulu.')
        return redirect(url_for('preprocessing'))

    try:

        file_csv = os.path.join(
            BASE_DIR,
            'model',
            'hasil_preprocessing.csv'
        )

        df = pd.read_csv(file_csv)

        df.iloc[:,0] = df.iloc[:,0].fillna('').astype(str)

        teks = df.iloc[:,0].apply(preprocess)

        X = vectorizer.transform(teks)

        pred = model.predict(X)

        df['sentimen'] = pred

        positif = int((df['sentimen']=='positif').sum())
        negatif = int((df['sentimen']=='negatif').sum())

        teks_pos = " ".join(
            df[df['sentimen']=='positif']
            .iloc[:,0]
            .astype(str)
        )

        teks_neg = " ".join(
            df[df['sentimen']=='negatif']
            .iloc[:,0]
            .astype(str)
        )

        if teks_pos.strip():
            WordCloud(
                width=500,
                height=300,
                background_color='white'
            ).generate(teks_pos)\
             .to_file('static/wordcloud_pos.png')

        if teks_neg.strip():
            WordCloud(
                width=500,
                height=300,
                background_color='white'
            ).generate(teks_neg)\
             .to_file('static/wordcloud_neg.png')

        top_pos = Counter(teks_pos.split()).most_common(10)
        top_neg = Counter(teks_neg.split()).most_common(10)

        data_ready = True

        return render_template(
            'dashboard.html',
            positif=positif,
            negatif=negatif,
            top_pos=top_pos,
            top_neg=top_neg,
            data_ready=data_ready,
            total_data=session.get('jumlah_akhir', len(df))
        )

    except Exception as e:

        flash(str(e))
        return redirect(url_for('scraping'))

# ======================
# PREDIKSI
# ======================
@app.route('/prediksi', methods=['GET', 'POST'])
def prediksi():
    if 'login' not in session:
        return redirect(url_for('login'))

    hasil = None
    probabilitas = None

    if request.method == 'POST':
        teks = request.form.get('teks')

        if teks:
            teks_clean = preprocess(teks)

            X = vectorizer.transform([teks_clean])
            pred = model.predict(X)[0]
            proba = model.predict_proba(X).max()

            hasil = pred
            probabilitas = round(float(proba), 3)

    return render_template(
        'prediksi.html',
        hasil=hasil,
        probabilitas=probabilitas
    )

@app.route('/cek_session')
def cek_session():
    return str(dict(session))
# ======================
# LOGOUT
# ======================
@app.route('/logout')
def logout():

    session.clear()

    return redirect(url_for('login'))

# ======================
# RUN APP
# ======================
if __name__ == '__main__':
    app.run(debug=True)