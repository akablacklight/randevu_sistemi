# Veritabanı Tasarımı

## users (kullanıcılar)
| sütun | tip | açıklama |
|---|---|---|
| id | sayı, PK | benzersiz numara |
| email | metin, benzersiz | giriş için |
| password_hash | metin | şifrenin hash'i |
| full_name | metin | ad soyad |
| role | metin | "owner" veya "customer" |
| created_at | tarih-saat | kayıt zamanı |

## businesses (işletmeler)
| sütun | tip | açıklama |
|---|---|---|
| id | sayı, PK | |
| owner_id | sayı, FK → users.id | işletmenin sahibi |
| name | metin | "Ahmet Berber" |
| slug | metin, benzersiz | linkte görünen ad: ahmet-berber |

## services (hizmetler)
| sütun | tip | açıklama |
|---|---|---|
| id | sayı, PK | |
| business_id | sayı, FK → businesses.id | hangi işletmenin |
| name | metin | "Saç kesimi" |
| duration_minutes | sayı | 30 |
| price | ondalık sayı | 300.00 |

## working_hours (çalışma saatleri)
| sütun | tip | açıklama |
|---|---|---|
| id | sayı, PK | |
| business_id | sayı, FK → businesses.id | |
| day_of_week | sayı | 0 = Pazartesi ... 6 = Pazar |
| open_time | saat | 09:00 |
| close_time | saat | 19:00 |
| staff_id | sayı, FK -> staff.id | |

## appointments (randevular)
| sütun | tip | açıklama |
|---|---|---|
| id | sayı, PK | |
| business_id | sayı, FK → businesses.id | |
| service_id | sayı, FK → services.id | |
| customer_id | sayı, FK → users.id | randevuyu alan |
| start_time | tarih-saat | başlangıç |
| end_time | tarih-saat | bitiş |
| status | metin | "booked", "cancelled", "no_show" |
| staff_id | sayı, FK -> staff.id | |

## staff (çalışanlar)
| sütun | tip | açıklama |
|---|---|---|
| id | sayı, PK | |
| business_id | sayı, FK → businesses.id | hangi işletmede çalışıyor |
| full_name | metin | "Can Demir" |
| is_active | evet/hayır | işten ayrıldıysa "hayır" |

## İlişkiler
- Bir kullanıcının bir işletmesi olabilir (1'e 1, ileride çoklu olabilir)
- Bir işletmenin birçok hizmeti var (1'e çok)
- Bir işletmenin her gün için bir çalışma saati var (1'e çok)
- Bir müşterinin birçok randevusu olabilir (1'e çok)
