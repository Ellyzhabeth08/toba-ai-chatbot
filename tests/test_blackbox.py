
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


BASE_URL = "http://127.0.0.1:8000"


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")

    browser = webdriver.Chrome(options=options)
    browser.get(BASE_URL)

    yield browser

    browser.quit()



def test_01_halaman_utama(driver):
    """Memastikan halaman utama TOBA-HALBENCH berhasil dibuka."""

    wait = WebDriverWait(driver, 20)

    chat_form = wait.until(
        EC.visibility_of_element_located(
            (By.ID, "chat-form")
        )
    )

    assert chat_form.is_displayed()

    print("\nHalaman utama TOBA-HALBENCH berhasil dibuka.")
    print("Formulir pertanyaan berhasil ditemukan.")

    input(
        "\nSilakan ambil screenshot halaman utama. "
        "Tekan ENTER jika sudah selesai."
    )




def test_02_pilihan_kategori(driver):
    """Memastikan kategori Wisata dan Penginapan tersedia."""

    category = driver.find_element(
        By.ID, "category-select"
    )

    options = category.find_elements(
        By.TAG_NAME, "option"
    )

    option_values = [
        option.get_attribute("value")
        for option in options
    ]

    assert "wisata" in option_values
    assert "penginapan" in option_values

    print("\nPilihan kategori berhasil ditemukan:")
    print(option_values)

    # Pilih kategori penginapan untuk bukti tampilan
    from selenium.webdriver.support.ui import Select

    Select(category).select_by_value("penginapan")

    input(
        "\nSilakan ambil screenshot Chrome. "
        "Tekan ENTER jika sudah selesai."
    )




def test_03_input_pertanyaan_kosong(driver):
    """Memastikan sistem menolak pertanyaan kosong."""

    question = driver.find_element(
        By.ID, "user-question"
    )

    question.clear()

    send_button = driver.find_element(
        By.ID, "send-button"
    )

    send_button.click()

    validation_message = question.get_attribute(
        "validationMessage"
    )

    assert validation_message != ""

    print("\nValidasi input kosong berhasil.")
    print("Pesan validasi:", validation_message)

    input(
        "\nSilakan ambil screenshot di Chrome. "
        "Tekan ENTER jika sudah selesai."
    )



def test_04_kueri_cepat(driver):
    """Memastikan tombol kueri cepat mengisi kolom pertanyaan."""

    question = driver.find_element(By.ID, "user-question")
    quick_query = driver.find_element(
        By.CSS_SELECTOR, ".query-chip"
    )

    quick_query.click()

    assert question.get_attribute("value").strip() != ""

    print("\nKueri cepat berhasil mengisi kolom pertanyaan.")

    input(
        "\nSilakan ambil screenshot di Chrome. "
        "Tekan ENTER jika sudah selesai."
    )


def test_05_pengiriman_pertanyaan_dan_hasil_empat_model(driver):
    """Memastikan hasil empat model ditampilkan setelah pertanyaan dikirim."""

    wait = WebDriverWait(driver, 900)

    question = driver.find_element(By.ID, "user-question")
    question.send_keys(
        "Jelaskan Pantai Lumban Bulbul di Kabupaten Toba."
    )

    driver.find_element(By.ID, "send-button").click()

    def hasil_selesai(browser):
        cards = browser.find_elements(
            By.CSS_SELECTOR, "#model-results .model-card"
        )

        error = browser.find_elements(
            By.CSS_SELECTOR, "#model-results .error-message"
        )

        if len(cards) == 4:
            return cards

        if error:
            return "ERROR: " + error[0].text

        return False

    result = wait.until(hasil_selesai)

    assert not isinstance(result, str), result
    assert len(result) == 4

    for card in result:
        assert card.find_element(
            By.CLASS_NAME, "model-status"
        ).text.strip() != ""

        assert card.find_element(
            By.CLASS_NAME, "model-answer"
        ).text.strip() != ""

    for card in result:
        assert card.find_element(
            By.CLASS_NAME, "model-status"
        ).text.strip() != ""

        assert card.find_element(
            By.CLASS_NAME, "model-answer"
        ).text.strip() != ""

    print("\nEmpat model berhasil menampilkan jawaban.")

    input(
        "\nSilakan periksa hasil jawaban di Chrome. "
        "Tekan ENTER di terminal jika sudah selesai."
    )
