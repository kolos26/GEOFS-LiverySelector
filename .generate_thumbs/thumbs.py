from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from time import sleep
import shutil
import json
import os
import hashlib

with open("../main.js", "r") as file:
    LSscript = file.read()

with open("./thumbs.json", "r") as data:
    thumb_data = json.loads(data.read())

with open("../livery.json", "r") as data:
    livery_json = json.loads(data.read())

#setup
chrome_options = webdriver.ChromeOptions()
prefs = {'profile.default_content_setting_values.automatic_downloads': 1}
chrome_options.add_experimental_option("prefs", prefs)
chrome_options.add_argument("--mute-audio")
chrome_options.add_argument("--headless=new")
driver = webdriver.Chrome(options = chrome_options)
driver.implicitly_wait(15)
driver.set_window_size(3200, 2400)
driver.get("https://www.geo-fs.com/geofs.php?la=45&lo=-15&al=1500&h=0")
driver.find_element(by=By.CLASS_NAME, value="fc-button-label").click()
driver.find_element(by=By.XPATH, value="/html/body/div[1]/div[3]/a").click()
sleep(5)
print("ad script")
driver.execute_script("document.getElementsByClassName('geofs-adbanner')[0].remove()")
sleep(5)
print("LS script")
driver.execute_script(LSscript)
sleep(5)
print("background script & setup")
driver.execute_script("""
        geofs.api.viewer.scene.globe.show = false;
        geofs.api.viewer.scene.backgroundColor = new Cesium.Color(1, 1, 1, 1);
        setTimeout(() => {
            geofs.fx.atmosphere.destroy();
            geofs.buildings.destroy();
            geofs.trees.destroy();
            geofs.preferences.weather.localTime = 16;
            geofs.preferences.weather.season = 50;
            weather.setManual();
            window.setupReady = true;
        },1);
        """)
WebDriverWait(driver, 60).until(
        lambda d: d.execute_script("return window.setupReady === true;")
    )

for id in thumb_data:
    print(f"get plane {id}")
    driver.execute_script(f"geofs.aircraft.instance.change({livery_json["aircrafts"][id]["acid"]})")
    sleep(10)
    print("prop script")
    driver.execute_script(thumb_data[id]["setup"])
    sleep(5)
    driver.execute_script("geofs.resetFlight()")
    driver.switch_to.alert.accept()
    driver.execute_script("geofs.doPause()")
    sleep(5)
    print("camera script")
    driver.execute_script(thumb_data[id]["camera"])
    sleep(5)
    print("setup pause")
    driver.execute_script("""
            geofs.togglePause();
            geofs.doPause();
            """)
    for i in range(len(livery_json["aircrafts"][id]["liveries"])):
        livery = livery_json["aircrafts"][id]["liveries"][i]
        filename = hashlib.md5(f"{livery["name"]}|{livery["credits"]}|{livery["texture"]}".encode("utf-8")).hexdigest()+".webp"
        if not os.path.exists(f"../thumbs/{id}/{filename}"):
            if ("materials" in livery):
                driver.execute_script(f"LiverySelector.loadLivery({livery["texture"]}, {livery_json["aircrafts"][id]["index"]}, {livery_json["aircrafts"][id]["parts"]}, {livery["materials"]})")
            else:
                driver.execute_script(f"LiverySelector.loadLivery({livery["texture"]}, {livery_json["aircrafts"][id]["index"]}, {livery_json["aircrafts"][id]["parts"]})")
            sleep(5)
            driver.execute_script("""
                        function createTag(name, attributes = {}, content = '') {
                            const el = document.createElement(name);
                            Object.keys(attributes || {}).forEach(k => el.setAttribute(k, attributes[k]));
                            if (('' + content).length) {
                                el.innerHTML = content;
                            }
                            return el;
                        }
            
                        function shoot(filename, w = 640, h = 480) {
                        geofs.api.viewer.scene.render();
                        const sceneImg = geofs.api.viewer.scene.canvas;
                        const canvas = createTag('canvas', {width: w, height: h});
                        const ctx = canvas.getContext('2d');
                        if (filename===undefined) {
                            ctx.fillStyle = "white";
                            ctx.fillRect(0, 0, canvas.width, canvas.height);
                            ctx.globalAlpha = 0.5;
                            ctx.font = '20px "Bahnschrift"';
                            ctx.fillStyle = "grey";
                            ctx.fillText("PLACEHOLDER", 200, 440);
                        }
                        ctx.drawImage(sceneImg, 0, 0, canvas.width, canvas.height);
                        const a = document.createElement('a');
                        a.setAttribute('href', canvas.toDataURL('image/webp'));
                        a.setAttribute('download', filename);
                        a.click();
                        window.shootReady = true;
                        }
                        shoot('"""+filename+"')")
            WebDriverWait(driver, 60).until(
                        lambda d: d.execute_script("return window.shootReady === true;")
                    )
            sleep(5)
            shutil.move(os.path.expanduser(f"~/Downloads/{filename}"), f"../thumbs/{id}/{filename}")
            livery["thumb"] = filename
        with open("../livery.json", "w", encoding="utf-8") as f:
            json.dump(livery_json, f, indent=4, ensure_ascii=False)

    print(f"generated {id}")


driver.quit()
with open("./thumbs/thumbs.json", "w") as data:
    data.write(json.dumps(thumb_data))