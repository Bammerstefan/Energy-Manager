"""Optional actual-browser responsive regression. Run with an installed Playwright Chromium."""
from pathlib import Path
import os
import shutil
import sys
from playwright.sync_api import sync_playwright

panel = Path(__file__).resolve().parents[1] / "custom_components/bamlabs_energy_manager/frontend/panel.js"
with sync_playwright() as pw:
    executable = next((p for p in (os.getenv("CHROMIUM_PATH"), pw.chromium.executable_path, "/usr/lib/chromium/chromium") if p and Path(p).is_file()), None)
    if not executable:
        print("SKIPPED: Chromium executable is not installed.")
        sys.exit(0)
    browser = pw.chromium.launch(executable_path=executable, args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.set_content("""<style>body{margin:0;--card-background-color:#202020;--primary-text-color:#eee;--secondary-text-color:#aaa;--divider-color:#444;--primary-background-color:#151515;--primary-color:#087eaa;--secondary-background-color:#333}</style><div id="frame"></div>""")
    page.add_script_tag(path=str(panel))
    page.evaluate("""() => {
      const p=document.createElement('bamlabs-energy-manager-panel');
      p.cfg={timezone:'Europe/Vienna',capacity:20,reserve:10,price:.3,charts:[],overview_order:['live'],hidden_sections:[],consumers:[],planes:[],ev_enabled:true,monitor_enabled:true};
      p._h={states:{},callWS:async()=>({})};
      p.refreshWeather=()=>{};p.refreshForecastReview=()=>{};p.refreshLearningAnalysis=()=>{};p.refreshBatteryOutlook=()=>{};p.refreshConsumerStats=()=>{};p.refreshFinance=()=>{};p.refreshHeatingAdvisor=()=>{};p.refreshEnergyBalance=()=>{};p.refreshSavings=()=>{};p.refreshSavingStandby=()=>{};p.refreshMobility=()=>{};p.refreshMonitor=()=>{};p.refreshLiveHistory=()=>{};p.refreshReports=()=>{};p.refreshDiagnostics=()=>{};
      document.querySelector('#frame').append(p);p.render();window.panel=p;
    }""")
    nav=page.locator("bamlabs-energy-manager-panel .panel-nav")
    mobile=nav.locator("#nav-mobile-toggle")
    solar=nav.locator('[data-nav-group="solar"]')
    assert not mobile.is_visible()
    assert solar.is_visible()
    assert nav.locator("button[data-tab]").count()==17
    solar.click()
    assert nav.locator("#nav-solar").is_visible()
    page.keyboard.press("Escape")
    assert not nav.locator("#nav-solar").is_visible()
    for width in (850, 768, 390, 320):
        # Actual panel width, independent of desktop viewport/HA outer sidebar.
        page.locator("#frame").evaluate("(e,w)=>e.style.width=w+'px'",width)
        assert mobile.is_visible()
        assert not solar.is_visible()
        mobile.click()
        assert solar.is_visible()
        solar.click()
        assert nav.locator('#nav-solar').is_visible()
        assert nav.evaluate("n=>n.scrollWidth<=n.clientWidth+1")
        nav.locator('[data-tab="Solarprognose"]').click()
        assert not solar.is_visible()
        assert "Solarprognose" in mobile.inner_text()
        # Restore overview to make the next accordion click deterministic.
        page.evaluate("()=>{panel.tab='Übersicht';panel.render()}")
    page.locator("#frame").evaluate("(e)=>e.style.width='1440px'")
    assert not mobile.is_visible()
    assert solar.is_visible()
    browser.close()
    print("Actual Chromium navigation checks passed at desktop, tablet and phone widths.")
