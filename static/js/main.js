// Chart.js için grafik fonksiyonları
let kaloriChart = null;
let harcananChart = null;

function initKaloriChart(canvasId, data) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;
    
    const labels = data.map(item => {
        const date = new Date(item.tarih);
        return date.toLocaleDateString('tr-TR', { day: 'numeric', month: 'short' });
    });
    const values = data.map(item => item.kalori);
    
    kaloriChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Kalori (kcal)',
                data: values,
                borderColor: '#8b5a9f',
                backgroundColor: 'rgba(139, 90, 159, 0.1)',
                borderWidth: 3,
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return value + ' kcal';
                        }
                    }
                }
            }
        }
    });
}

function initHarcananChart(canvasId, data) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;
    
    const labels = data.map(item => {
        const date = new Date(item.tarih);
        return date.toLocaleDateString('tr-TR', { day: 'numeric', month: 'short' });
    });
    const values = data.map(item => item.kalori);
    
    harcananChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Harcanan Kalori (kcal)',
                data: values,
                borderColor: '#ff6b9d',
                backgroundColor: 'rgba(255, 107, 157, 0.1)',
                borderWidth: 3,
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return value + ' kcal';
                        }
                    }
                }
            }
        }
    });
}

// Besin arama fonksiyonu
let besinAramaTimeout = null;

function besinAra(input) {
    clearTimeout(besinAramaTimeout);
    
    const arama = input.value.trim();
    const resultsContainer = document.getElementById('besin-arama-sonuclari');
    
    if (arama.length < 2) {
        resultsContainer.innerHTML = '';
        return;
    }
    
    besinAramaTimeout = setTimeout(() => {
        fetch('/api/besin_ara', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ arama: arama })
        })
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                resultsContainer.innerHTML = '<div class="error-message">' + data.error + '</div>';
                return;
            }
            
            if (data.length === 0) {
                resultsContainer.innerHTML = '<div class="empty-state">Besin bulunamadı</div>';
                return;
            }
            
            let html = '';
            data.forEach(besin => {
                html += `
                    <div class="search-result-item" onclick="besinSec(${besin.besin_id}, '${besin.besin_adi}', ${besin.kalori_100gram})">
                        <strong>${besin.besin_adi}</strong><br>
                        <small>100g: ${besin.kalori_100gram} kcal</small>
                    </div>
                `;
            });
            
            resultsContainer.innerHTML = html;
        })
        .catch(error => {
            console.error('Hata:', error);
            resultsContainer.innerHTML = '<div class="error-message">Arama sırasında hata oluştu</div>';
        });
    }, 300);
}

let secilenBesinId = null;
let secilenBesinAdi = '';

function besinSec(besinId, besinAdi, kalori) {
    secilenBesinId = besinId;
    secilenBesinAdi = besinAdi;
    document.getElementById('besin-input').value = besinAdi;
    document.getElementById('besin-arama-sonuclari').innerHTML = '';
    document.getElementById('besin-gram').focus();
}

function besinEkle() {
    if (!secilenBesinId) {
        alert('Lütfen bir besin seçin');
        return;
    }
    
    const gram = parseFloat(document.getElementById('besin-gram').value);
    if (!gram || gram <= 0) {
        alert('Lütfen geçerli bir gram değeri girin');
        return;
    }
    
    fetch('/api/besin_ekle', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            besin_id: secilenBesinId,
            gram: gram
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            alert('Hata: ' + data.error);
            return;
        }
        
        alert('Besin başarıyla eklendi!');
        location.reload();
    })
    .catch(error => {
        console.error('Hata:', error);
        alert('Besin eklenirken hata oluştu');
    });
}

function favoriEkle(besinId) {
    fetch('/api/favori_ekle', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            besin_id: besinId
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            alert('Hata: ' + data.error);
            return;
        }
        
        alert('Favorilere eklendi!');
        location.reload();
    })
    .catch(error => {
        console.error('Hata:', error);
        alert('Favori eklenirken hata oluştu');
    });
}

function favoriSil(favoriId) {
    if (!confirm('Bu besini favorilerden silmek istediğinize emin misiniz?')) {
        return;
    }
    
    fetch('/api/favori_sil', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            favori_id: favoriId
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            alert('Hata: ' + data.error);
            return;
        }
        
        location.reload();
    })
    .catch(error => {
        console.error('Hata:', error);
        alert('Favori silinirken hata oluştu');
    });
}

function besinKayitSil(kayitId) {
    if (!confirm('Bu kaydı silmek istediğinize emin misiniz?')) {
        return;
    }
    
    fetch('/api/besin_kayit_sil', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            kayit_id: kayitId
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            alert('Hata: ' + data.error);
            return;
        }
        
        location.reload();
    })
    .catch(error => {
        console.error('Hata:', error);
        alert('Kayıt silinirken hata oluştu');
    });
}

function hedefKaloriGuncelle() {
    const hedef = parseFloat(document.getElementById('hedef-kalori-input').value);
    if (!hedef || hedef <= 0) {
        alert('Lütfen geçerli bir hedef kalori değeri girin');
        return;
    }
    
    fetch('/api/hedef_kalori_guncelle', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            hedef_kalori: hedef
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            alert('Hata: ' + data.error);
            return;
        }
        
        alert('Hedef kalori güncellendi!');
        location.reload();
    })
    .catch(error => {
        console.error('Hata:', error);
        alert('Hedef kalori güncellenirken hata oluştu');
    });
}

function aktiviteEkle() {
    const aktiviteId = parseInt(document.getElementById('aktivite-select').value);
    const sure = parseFloat(document.getElementById('aktivite-sure').value);
    
    if (!aktiviteId || !sure || sure <= 0) {
        alert('Lütfen aktivite ve süre bilgilerini girin');
        return;
    }
    
    fetch('/api/aktivite_ekle', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            aktivite_id: aktiviteId,
            sure: sure
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            alert('Hata: ' + data.error);
            return;
        }
        
        alert('Aktivite başarıyla eklendi!');
        location.reload();
    })
    .catch(error => {
        console.error('Hata:', error);
        alert('Aktivite eklenirken hata oluştu');
    });
}

function aktiviteKayitSil(kayitId) {
    if (!confirm('Bu aktivite kaydını silmek istediğinize emin misiniz?')) {
        return;
    }
    
    fetch('/api/aktivite_kayit_sil', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            kayit_id: kayitId
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            alert('Hata: ' + data.error);
            return;
        }
        
        location.reload();
    })
    .catch(error => {
        console.error('Hata:', error);
        alert('Aktivite kaydı silinirken hata oluştu');
    });
}

function profilGuncelle() {
    const mail = document.getElementById('profil-mail').value;
    const boy = parseFloat(document.getElementById('profil-boy').value);
    const kilo = parseFloat(document.getElementById('profil-kilo').value);
    const yas = parseInt(document.getElementById('profil-yas').value);
    const sifre = document.getElementById('profil-sifre').value;
    const sifreTekrar = document.getElementById('profil-sifre-tekrar').value;
    
    if (sifre && sifre !== sifreTekrar) {
        alert('Şifreler eşleşmiyor!');
        return;
    }
    
    fetch('/api/profil_guncelle', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            mail: mail,
            boy: boy,
            kilo: kilo,
            yas: yas,
            sifre: sifre || ''
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            alert('Hata: ' + data.error);
            return;
        }
        
        alert('Profil bilgileri güncellendi!');
        if (sifre) {
            location.href = '/logout';
        }
    })
    .catch(error => {
        console.error('Hata:', error);
        alert('Profil güncellenirken hata oluştu');
    });
}

// Aktiviteleri yükle
function yukleAktiviteler() {
    fetch('/api/aktiviteler')
        .then(response => response.json())
        .then(data => {
            const select = document.getElementById('aktivite-select');
            if (select) {
                select.innerHTML = '<option value="">Aktivite Seçin</option>';
                data.forEach(aktivite => {
                    const option = document.createElement('option');
                    option.value = aktivite.aktivite_id;
                    option.textContent = `${aktivite.aktivite_adi} (${aktivite.kalori_dakika} kcal/dakika)`;
                    select.appendChild(option);
                });
            }
        })
        .catch(error => {
            console.error('Aktiviteler yüklenirken hata:', error);
        });
}

// Sayfa yüklendiğinde aktiviteleri yükle
if (document.getElementById('aktivite-select')) {
    yukleAktiviteler();
}
