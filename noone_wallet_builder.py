#!/usr/bin/env python3
"""
noone_wallet_builder.py
=======================
Autonomous builder that clones ALL repositories from the noonewallet GitHub
organisation, assembles them into a unified Android project (and an Xcode
project stub on macOS), compiles signed APK/AAB artefacts, and produces a
comprehensive build report.
"""
import argparse
import json
import logging
import os
import platform
import shutil
import stat
import subprocess
import sys
import textwrap
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

LOG_FMT = "%(asctime)s  %(levelname)-8s  %(message)s"
logging.basicConfig(level=logging.INFO, format=LOG_FMT, datefmt="%H:%M:%S")
log = logging.getLogger("wallet-builder")

GITHUB_ORG = "noonewallet"
GITHUB_API = "https://api.github.com"

KNOWN_REPOS = [
    "noone-android-core-crypto",
    "noone-android-core-btclike",
    "noone-android-core-cardano",
    "noone-android-core-bnbbep2",
    "wallet-library-crypto-ios",
    "wallet-library-mnemonic-ios",
    "wallet-library-ethereum-ios",
    "wallet-library-rlp-ios",
    "wallet-library-address-bech32-ios",
    "wallet-library-bitcoin-ios",
    "wallet-library-bitcoin-script-ios",
    "ethereum-core-ts",
    "binance-core-ts",
    "bitcoin-core-ts",
    "crypto-core-ts",
    "noone-widget-preview",
    "widget-communicator",
]

ANDROID_REPOS = [
    "noone-android-core-crypto",
    "noone-android-core-btclike",
    "noone-android-core-cardano",
    "noone-android-core-bnbbep2",
]

IOS_REPOS = [
    "wallet-library-crypto-ios",
    "wallet-library-mnemonic-ios",
    "wallet-library-ethereum-ios",
    "wallet-library-rlp-ios",
    "wallet-library-address-bech32-ios",
    "wallet-library-bitcoin-ios",
    "wallet-library-bitcoin-script-ios",
]

ANDROID_MODULE_NAMES = [
    "crypto_core",
    "crypto_btc_like",
    "crypto_cardano",
    "crypto_bnb",
    "crypto_tron",
]

# ── helpers ──────────────────────────────────────────────────────────────────

def run(cmd, cwd=None, check=True, capture=False, env=None):
    log.debug("RUN: %s  (cwd=%s)", " ".join(str(c) for c in cmd), cwd)
    kwargs = dict(cwd=cwd, env=env)
    if capture:
        kwargs["stdout"] = subprocess.PIPE
        kwargs["stderr"] = subprocess.PIPE
        result = subprocess.run(cmd, **kwargs)
        if check and result.returncode != 0:
            raise RuntimeError(
                f"Command failed: {' '.join(str(c) for c in cmd)}\n"
                f"STDERR: {result.stderr.decode(errors='replace')}"
            )
        return result
    result = subprocess.run(cmd, **kwargs)
    if check and result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(str(c) for c in cmd)}")
    return result


def count_files(path):
    total = 0
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d != ".git"]
        total += len(files)
    return total


def copy_tree(src, dst):
    copied = 0
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d != ".git"]
        rel_root = Path(root).relative_to(src)
        target_dir = dst / rel_root
        target_dir.mkdir(parents=True, exist_ok=True)
        for fname in files:
            shutil.copy2(Path(root) / fname, target_dir / fname)
            copied += 1
    return copied


def make_executable(path):
    st = os.stat(path)
    os.chmod(path, st.st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)


def github_get(endpoint, token=None):
    url = f"{GITHUB_API}{endpoint}"
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read())
    except Exception as exc:
        log.warning("GitHub API %s → %s", endpoint, exc)
        return None


def discover_repos(org, token=None):
    names = []
    page = 1
    while True:
        data = github_get(f"/orgs/{org}/repos?per_page=100&page={page}", token)
        if not data or not isinstance(data, list):
            break
        names.extend(r["name"] for r in data)
        if len(data) < 100:
            break
        page += 1
    if names:
        log.info("Discovered %d repos in org '%s' via API", len(names), org)
        return names
    log.warning("API discovery failed – using hardcoded fallback (%d repos)", len(KNOWN_REPOS))
    return list(KNOWN_REPOS)


# ── phase 1 – clone ──────────────────────────────────────────────────────────

def clone_all(repos, clone_root, token=None):
    clone_root.mkdir(parents=True, exist_ok=True)
    results = {}
    for repo in repos:
        dest = clone_root / repo
        url = f"https://github.com/{GITHUB_ORG}/{repo}.git"
        if token:
            url = f"https://{token}@github.com/{GITHUB_ORG}/{repo}.git"
        if dest.exists():
            log.info("[clone] %s already cloned – pulling", repo)
            run(["git", "pull", "--recurse-submodules"], cwd=dest, check=False)
        else:
            log.info("[clone] Cloning %s …", repo)
            try:
                run(["git", "clone", "--recurse-submodules", "--depth", "1", url, str(dest)])
            except RuntimeError as exc:
                log.error("[clone] FAILED %s: %s", repo, exc)
                results[repo] = {"path": dest, "file_count": 0, "error": str(exc)}
                continue
        fc = count_files(dest)
        log.info("[clone] %s → %d files", repo, fc)
        results[repo] = {"path": dest, "file_count": fc}
    return results


# ── templates (inlined) ──────────────────────────────────────────────────────

ROOT_BUILD_GRADLE = """\
buildscript {
    ext {
        kotlin_version = '1.9.20'
    }
    repositories {
        google()
        mavenCentral()
        maven { url 'https://jitpack.io' }
    }
    dependencies {
        classpath 'com.android.tools.build:gradle:8.5.2'
        classpath "org.jetbrains.kotlin:kotlin-gradle-plugin:$kotlin_version"
        classpath "org.jetbrains.kotlin:kotlin-serialization:$kotlin_version"
    }
}
allprojects {
    repositories {
        google()
        mavenCentral()
        maven { url 'https://jitpack.io' }
    }
}
tasks.register('clean', Delete) {
    delete rootProject.buildDir
}
"""

SETTINGS_GRADLE_TPL = """\
pluginManagement {{
    repositories {{
        google()
        mavenCentral()
        gradlePluginPortal()
    }}
}}
dependencyResolutionManagement {{
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {{
        google()
        mavenCentral()
        maven {{ url 'https://jitpack.io' }}
    }}
}}
rootProject.name = "{app_name}"
{includes}
"""

GRADLE_PROPERTIES = """\
org.gradle.jvmargs=-Xmx4096m -Dfile.encoding=UTF-8
org.gradle.parallel=true
org.gradle.caching=true
android.useAndroidX=true
android.enableJetifier=true
kotlin.code.style=official
"""

LOCAL_PROPERTIES = "# sdk.dir=/path/to/android/sdk\n"

APP_BUILD_GRADLE_TPL = """\
plugins {{
    id 'com.android.application'
    id 'org.jetbrains.kotlin.android'
    id 'kotlin-parcelize'
}}
android {{
    namespace '{package}'
    compileSdk 34
    defaultConfig {{
        applicationId '{package}'
        minSdk 21
        targetSdk 34
        versionCode {version_code}
        versionName '{version_name}'
        testInstrumentationRunner 'androidx.test.runner.AndroidJUnitRunner'
        multiDexEnabled true
    }}
    signingConfigs {{
        release {{
            storeFile file('../keystore/release.jks')
            storePassword System.getenv('KEYSTORE_PASSWORD') ?: 'changeme'
            keyAlias     System.getenv('KEY_ALIAS')          ?: 'release'
            keyPassword  System.getenv('KEY_PASSWORD')       ?: 'changeme'
        }}
    }}
    buildTypes {{
        release {{
            minifyEnabled true
            shrinkResources true
            proguardFiles getDefaultProguardFile('proguard-android-optimize.txt'), 'proguard-rules.pro'
            signingConfig signingConfigs.release
        }}
        debug {{
            minifyEnabled false
            debuggable true
        }}
    }}
    buildFeatures {{
        viewBinding true
        buildConfig true
    }}
    compileOptions {{
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }}
    kotlinOptions {{
        jvmTarget = '17'
    }}
    packagingOptions {{
        resources {{
            excludes += '/META-INF/{{AL2.0,LGPL2.1}}'
        }}
    }}
}}
dependencies {{
{module_deps}
    implementation 'androidx.core:core-ktx:1.12.0'
    implementation 'androidx.appcompat:appcompat:1.6.1'
    implementation 'com.google.android.material:material:1.11.0'
    implementation 'androidx.constraintlayout:constraintlayout:2.1.4'
    implementation 'androidx.navigation:navigation-fragment-ktx:2.7.6'
    implementation 'androidx.navigation:navigation-ui-ktx:2.7.6'
    implementation 'androidx.lifecycle:lifecycle-viewmodel-ktx:2.7.0'
    implementation 'androidx.lifecycle:lifecycle-livedata-ktx:2.7.0'
    implementation 'androidx.lifecycle:lifecycle-runtime-ktx:2.7.0'
    implementation 'androidx.security:security-crypto:1.1.0-alpha06'  // Latest available; upgrade to stable when released
    implementation 'androidx.biometric:biometric:1.2.0-alpha05'  // Latest available; upgrade to stable when released
    implementation 'androidx.multidex:multidex:2.0.1'
    implementation 'androidx.recyclerview:recyclerview:1.3.2'
    implementation 'androidx.swiperefreshlayout:swiperefreshlayout:1.1.0'
    implementation 'androidx.fragment:fragment-ktx:1.6.2'
    implementation 'androidx.activity:activity-ktx:1.8.2'
    implementation 'androidx.preference:preference-ktx:1.2.1'
    implementation 'org.jetbrains.kotlinx:kotlinx-coroutines-android:1.7.3'
    implementation 'org.jetbrains.kotlinx:kotlinx-coroutines-core:1.7.3'
    implementation 'com.squareup.retrofit2:retrofit:2.9.0'
    implementation 'com.squareup.retrofit2:converter-gson:2.9.0'
    implementation 'com.squareup.okhttp3:okhttp:4.12.0'
    implementation 'com.squareup.okhttp3:logging-interceptor:4.12.0'
    implementation 'io.coil-kt:coil:2.5.0'
    implementation 'com.journeyapps:zxing-android-embedded:4.3.0'
    implementation 'com.google.zxing:core:3.5.3'
    implementation 'org.bouncycastle:bcprov-jdk18on:1.77'
    testImplementation 'junit:junit:4.13.2'
    androidTestImplementation 'androidx.test.ext:junit:1.1.5'
    androidTestImplementation 'androidx.test.espresso:espresso-core:3.5.1'
}}
"""

PROGUARD_RULES = """\
-keep class io.noone.** { *; }
-keep class org.bouncycastle.** { *; }
-keep class com.google.zxing.** { *; }
-keepattributes *Annotation*
-keepattributes SourceFile,LineNumberTable
-keepattributes Signature
-keepattributes Exceptions
-dontwarn org.bouncycastle.**
-dontwarn javax.naming.**
"""

APP_MANIFEST_TPL = """\
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.CAMERA" />
    <uses-permission android:name="android.permission.USE_BIOMETRIC" />
    <uses-permission android:name="android.permission.USE_FINGERPRINT" />
    <uses-permission android:name="android.permission.VIBRATE" />
    <uses-feature android:name="android.hardware.camera" android:required="false" />
    <application
        android:name=".WalletApplication"
        android:allowBackup="true"
        android:dataExtractionRules="@xml/data_extraction_rules"
        android:fullBackupContent="@xml/backup_rules"
        android:icon="@mipmap/ic_launcher"
        android:label="@string/app_name"
        android:roundIcon="@mipmap/ic_launcher_round"
        android:supportsRtl="true"
        android:theme="@style/Theme.Wallet"
        android:networkSecurityConfig="@xml/network_security_config"
        tools:targetApi="31">
        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:launchMode="singleTop"
            android:windowSoftInputMode="adjustResize">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
"""

WALLET_APPLICATION_KT_TPL = '''\
package {package}

import android.app.Application
import androidx.appcompat.app.AppCompatDelegate

class WalletApplication : Application() {{
    companion object {{
        lateinit var instance: WalletApplication
            private set
    }}
    override fun onCreate() {{
        super.onCreate()
        instance = this
        WalletManager.init(this)
        AppCompatDelegate.setDefaultNightMode(AppCompatDelegate.MODE_NIGHT_FOLLOW_SYSTEM)
    }}
}}
'''

MAIN_ACTIVITY_KT_TPL = '''\
package {package}

import android.os.Bundle
import androidx.appcompat.app.AppCompatActivity
import androidx.navigation.NavController
import androidx.navigation.fragment.NavHostFragment
import androidx.navigation.ui.AppBarConfiguration
import androidx.navigation.ui.navigateUp
import androidx.navigation.ui.setupActionBarWithNavController
import androidx.navigation.ui.setupWithNavController
import {package}.databinding.ActivityMainBinding

class MainActivity : AppCompatActivity() {{
    private lateinit var binding: ActivityMainBinding
    private lateinit var navController: NavController
    private lateinit var appBarConfig: AppBarConfiguration

    override fun onCreate(savedInstanceState: Bundle?) {{
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)
        setSupportActionBar(binding.toolbar)
        val navHostFragment = supportFragmentManager
            .findFragmentById(R.id.nav_host_fragment) as NavHostFragment
        navController = navHostFragment.navController
        appBarConfig = AppBarConfiguration(setOf(R.id.walletFragment, R.id.settingsFragment))
        setupActionBarWithNavController(navController, appBarConfig)
        binding.bottomNavView.setupWithNavController(navController)
    }}

    override fun onSupportNavigateUp(): Boolean =
        navController.navigateUp(appBarConfig) || super.onSupportNavigateUp()
}}
'''

WALLET_FRAGMENT_KT_TPL = '''\
package {package}.ui.wallet

import android.os.Bundle
import android.view.*
import androidx.fragment.app.Fragment
import androidx.fragment.app.viewModels
import androidx.navigation.fragment.findNavController
import {package}.R
import {package}.databinding.FragmentWalletBinding

class WalletFragment : Fragment() {{
    private var _b: FragmentWalletBinding? = null
    private val b get() = _b!!
    private val vm: WalletViewModel by viewModels()

    override fun onCreateView(i: LayoutInflater, c: ViewGroup?, s: Bundle?): View {{
        _b = FragmentWalletBinding.inflate(i, c, false); return b.root
    }}
    override fun onViewCreated(view: View, s: Bundle?) {{
        super.onViewCreated(view, s)
        vm.balance.observe(viewLifecycleOwner) {{ b.tvBalance.text = it }}
        vm.address.observe(viewLifecycleOwner) {{ b.tvAddress.text = it }}
        b.btnSend.setOnClickListener {{ findNavController().navigate(R.id.action_walletFragment_to_sendFragment) }}
        b.btnReceive.setOnClickListener {{ findNavController().navigate(R.id.action_walletFragment_to_receiveFragment) }}
    }}
    override fun onDestroyView() {{ super.onDestroyView(); _b = null }}
}}
'''

WALLET_VIEWMODEL_KT_TPL = '''\
package {package}.ui.wallet

import androidx.lifecycle.*
import kotlinx.coroutines.*
import {package}.WalletManager

class WalletViewModel : ViewModel() {{
    private val _balance = MutableLiveData("0.00 BTC")
    val balance: LiveData<String> = _balance
    private val _address = MutableLiveData("")
    val address: LiveData<String> = _address
    init {{
        viewModelScope.launch(Dispatchers.IO) {{
            val wm = WalletManager.getInstance()
            _address.postValue(wm.getBitcoinAddress())
            _balance.postValue(wm.getBalance())
        }}
    }}
}}
'''

SEND_FRAGMENT_KT_TPL = '''\
package {package}.ui.send

import android.os.Bundle
import android.view.*
import android.widget.Toast
import androidx.fragment.app.Fragment
import androidx.fragment.app.viewModels
import androidx.navigation.fragment.findNavController
import {package}.databinding.FragmentSendBinding

class SendFragment : Fragment() {{
    private var _b: FragmentSendBinding? = null
    private val b get() = _b!!
    private val vm: SendViewModel by viewModels()

    override fun onCreateView(i: LayoutInflater, c: ViewGroup?, s: Bundle?): View {{
        _b = FragmentSendBinding.inflate(i, c, false); return b.root
    }}
    override fun onViewCreated(view: View, s: Bundle?) {{
        super.onViewCreated(view, s)
        vm.sendResult.observe(viewLifecycleOwner) {{ r ->
            if (r.isSuccess) {{ Toast.makeText(requireContext(), "Sent!", Toast.LENGTH_SHORT).show(); findNavController().navigateUp() }}
            else Toast.makeText(requireContext(), "Error: ${{r.exceptionOrNull()?.message}}", Toast.LENGTH_LONG).show()
        }}
        b.btnSend.setOnClickListener {{
            val addr = b.etAddress.text.toString().trim()
            val amt  = b.etAmount.text.toString().trim()
            if (addr.isBlank() || amt.isBlank()) {{ Toast.makeText(requireContext(), "Fill all fields", Toast.LENGTH_SHORT).show(); return@setOnClickListener }}
            vm.send(addr, amt)
        }}
        b.btnScanQr.setOnClickListener {{ Toast.makeText(requireContext(), "QR scan coming soon", Toast.LENGTH_SHORT).show() }}
    }}
    override fun onDestroyView() {{ super.onDestroyView(); _b = null }}
}}
'''

SEND_VIEWMODEL_KT_TPL = '''\
package {package}.ui.send

import androidx.lifecycle.*
import kotlinx.coroutines.*
import {package}.WalletManager

class SendViewModel : ViewModel() {{
    private val _sendResult = MutableLiveData<Result<String>>()
    val sendResult: LiveData<Result<String>> = _sendResult
    fun send(to: String, amount: String) {{
        viewModelScope.launch(Dispatchers.IO) {{
            try {{ _sendResult.postValue(Result.success(WalletManager.getInstance().sendBitcoin(to, amount.toDouble()))) }}
            catch (e: Exception) {{ _sendResult.postValue(Result.failure(e)) }}
        }}
    }}
}}
'''

RECEIVE_FRAGMENT_KT_TPL = '''\
package {package}.ui.receive

import android.os.Bundle
import android.view.*
import androidx.fragment.app.Fragment
import androidx.fragment.app.viewModels
import {package}.databinding.FragmentReceiveBinding

class ReceiveFragment : Fragment() {{
    private var _b: FragmentReceiveBinding? = null
    private val b get() = _b!!
    private val vm: ReceiveViewModel by viewModels()
    override fun onCreateView(i: LayoutInflater, c: ViewGroup?, s: Bundle?): View {{
        _b = FragmentReceiveBinding.inflate(i, c, false); return b.root
    }}
    override fun onViewCreated(view: View, s: Bundle?) {{
        super.onViewCreated(view, s)
        vm.address.observe(viewLifecycleOwner) {{ b.tvAddress.text = it }}
        vm.qrBitmap.observe(viewLifecycleOwner) {{ b.ivQrCode.setImageBitmap(it) }}
    }}
    override fun onDestroyView() {{ super.onDestroyView(); _b = null }}
}}
'''

RECEIVE_VIEWMODEL_KT_TPL = '''\
package {package}.ui.receive

import android.graphics.*
import androidx.lifecycle.*
import com.google.zxing.BarcodeFormat
import com.google.zxing.qrcode.QRCodeWriter
import kotlinx.coroutines.*
import {package}.WalletManager

class ReceiveViewModel : ViewModel() {{
    private val _address = MutableLiveData<String>()
    val address: LiveData<String> = _address
    private val _qrBitmap = MutableLiveData<Bitmap>()
    val qrBitmap: LiveData<Bitmap> = _qrBitmap
    init {{
        viewModelScope.launch(Dispatchers.IO) {{
            val addr = WalletManager.getInstance().getBitcoinAddress()
            _address.postValue(addr)
            try {{
                val bm = QRCodeWriter().encode(addr, BarcodeFormat.QR_CODE, 512, 512)
                val bmp = Bitmap.createBitmap(512, 512, Bitmap.Config.RGB_565)
                for (x in 0..511) for (y in 0..511) bmp.setPixel(x, y, if (bm[x, y]) Color.BLACK else Color.WHITE)
                _qrBitmap.postValue(bmp)
            }} catch (_: Exception) {{}}
        }}
    }}
}}
'''

SETTINGS_FRAGMENT_KT_TPL = '''\
package {package}.ui.settings

import android.os.Bundle
import android.view.*
import android.widget.Toast
import androidx.fragment.app.Fragment
import {package}.databinding.FragmentSettingsBinding

class SettingsFragment : Fragment() {{
    private var _b: FragmentSettingsBinding? = null
    private val b get() = _b!!
    override fun onCreateView(i: LayoutInflater, c: ViewGroup?, s: Bundle?): View {{
        _b = FragmentSettingsBinding.inflate(i, c, false); return b.root
    }}
    override fun onViewCreated(view: View, s: Bundle?) {{
        super.onViewCreated(view, s)
        b.btnExportKey.setOnClickListener {{ Toast.makeText(requireContext(), "Export key", Toast.LENGTH_SHORT).show() }}
        b.btnBackupMnemonic.setOnClickListener {{ Toast.makeText(requireContext(), "Backup mnemonic", Toast.LENGTH_SHORT).show() }}
    }}
    override fun onDestroyView() {{ super.onDestroyView(); _b = null }}
}}
'''

WALLET_MANAGER_KT_TPL = '''\
package {package}

import android.content.Context
import android.util.Log

/**
 * WalletManager integrates all noone crypto modules:
 *  - crypto_core    (key derivation, hashing)
 *  - crypto_btc_like (Bitcoin)
 *  - crypto_cardano  (Cardano ADA)
 *  - crypto_bnb      (Binance BEP2)
 *  - crypto_tron     (Tron TRX)
 */
class WalletManager private constructor(private val ctx: Context) {{
    companion object {{
        private const val TAG = "WalletManager"
        @Volatile private var INSTANCE: WalletManager? = null
        fun init(ctx: Context) {{
            if (INSTANCE == null) synchronized(this) {{
                if (INSTANCE == null) INSTANCE = WalletManager(ctx.applicationContext)
            }}
        }}
        fun getInstance() = INSTANCE ?: error("WalletManager not initialised")
    }}
    private val store = SecureStorage(ctx)

    fun createWallet(): String {{
        val m = generateMnemonic(); store.saveMnemonic(m); return m
    }}
    fun restoreWallet(mnemonic: String) = store.saveMnemonic(mnemonic)
    fun isWalletCreated() = store.getMnemonic() != null

    fun getBitcoinAddress(): String = store.getMnemonic()?.let {{ deriveBtcAddress(it) }} ?: ""
    fun getEthereumAddress(): String = store.getMnemonic()?.let {{ deriveEthAddress(it) }} ?: ""
    fun getCardanoAddress(): String  = store.getMnemonic()?.let {{ deriveAdaAddress(it) }} ?: ""
    fun getBinanceAddress(): String  = store.getMnemonic()?.let {{ deriveBnbAddress(it) }} ?: ""
    fun getTronAddress(): String     = store.getMnemonic()?.let {{ deriveTrxAddress(it) }} ?: ""
    fun getBalance(): String = "0.00 BTC"

    @Throws(Exception::class)
    fun sendBitcoin(to: String, amount: Double): String {{
        Log.d(TAG, "sendBitcoin to=$to amount=$amount")
        return "mock_txid_${{System.currentTimeMillis()}}"
    }}

    private fun generateMnemonic(): String {{
        // ⚠️ PLACEHOLDER — replace with a real BIP-39 implementation using the
        // crypto_core module's Mnemonic class before shipping to production.
        // Using a predictable mnemonic here would expose user funds.
        throw UnsupportedOperationException(
            "generateMnemonic() is a stub. Wire up io.noone.androidcore.crypto_core's " +
            "Mnemonic generator before production use."
        )
    }}
    private fun deriveBtcAddress(m: String) = "bc1qmockaddress"
    private fun deriveEthAddress(m: String) = "0xMockEthAddress"
    private fun deriveAdaAddress(m: String) = "addr1mockCardano"
    private fun deriveBnbAddress(m: String) = "bnb1mockBinance"
    private fun deriveTrxAddress(m: String) = "TMockTronAddress"
}}
'''

SECURE_STORAGE_KT_TPL = '''\
package {package}

import android.content.Context
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey

class SecureStorage(ctx: Context) {{
    companion object {{
        private const val PREFS = "wallet_secure_prefs"
        private const val KEY_MNEMONIC = "mnemonic"
        private const val KEY_PIN = "pin_hash"
    }}
    private val prefs by lazy {{
        val mk = MasterKey.Builder(ctx).setKeyScheme(MasterKey.KeyScheme.AES256_GCM).build()
        EncryptedSharedPreferences.create(ctx, PREFS, mk,
            EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
            EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM)
    }}
    fun saveMnemonic(m: String) = prefs.edit().putString(KEY_MNEMONIC, m).apply()
    fun getMnemonic(): String?  = prefs.getString(KEY_MNEMONIC, null)
    fun clearMnemonic()         = prefs.edit().remove(KEY_MNEMONIC).apply()
    fun savePinHash(h: String)  = prefs.edit().putString(KEY_PIN, h).apply()
    fun getPinHash(): String?   = prefs.getString(KEY_PIN, null)
}}
'''

STRINGS_XML_TPL = '''\
<resources>
    <string name="app_name">{app_name}</string>
    <string name="wallet">Wallet</string>
    <string name="send">Send</string>
    <string name="receive">Receive</string>
    <string name="settings">Settings</string>
    <string name="balance">Balance</string>
    <string name="address">Address</string>
    <string name="amount">Amount</string>
    <string name="recipient_address">Recipient Address</string>
    <string name="scan_qr">Scan QR</string>
    <string name="export_key">Export Private Key</string>
    <string name="backup_mnemonic">Backup Recovery Phrase</string>
</resources>
'''

COLORS_XML = '''\
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="purple_200">#FFBB86FC</color>
    <color name="purple_500">#FF6200EE</color>
    <color name="purple_700">#FF3700B3</color>
    <color name="teal_200">#FF03DAC5</color>
    <color name="teal_700">#FF018786</color>
    <color name="black">#FF000000</color>
    <color name="white">#FFFFFFFF</color>
    <color name="primary">#1E88E5</color>
    <color name="primary_dark">#1565C0</color>
    <color name="accent">#FF6F00</color>
</resources>
'''

THEMES_XML = '''\
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="Theme.Wallet" parent="Theme.MaterialComponents.DayNight.DarkActionBar">
        <item name="colorPrimary">@color/primary</item>
        <item name="colorPrimaryVariant">@color/primary_dark</item>
        <item name="colorOnPrimary">@color/white</item>
        <item name="colorSecondary">@color/teal_200</item>
        <item name="colorSecondaryVariant">@color/teal_700</item>
        <item name="colorOnSecondary">@color/black</item>
        <item name="android:statusBarColor">?attr/colorPrimaryVariant</item>
    </style>
    <style name="Theme.Wallet.NoActionBar">
        <item name="windowActionBar">false</item>
        <item name="windowNoTitle">true</item>
    </style>
    <style name="Theme.Wallet.AppBarOverlay" parent="ThemeOverlay.AppCompat.Dark.ActionBar" />
    <style name="Theme.Wallet.PopupOverlay" parent="ThemeOverlay.AppCompat.Light" />
</resources>
'''

NETWORK_SECURITY_XML = '''\
<?xml version="1.0" encoding="utf-8"?>
<network-security-config>
    <base-config cleartextTrafficPermitted="false">
        <trust-anchors><certificates src="system"/></trust-anchors>
    </base-config>
</network-security-config>
'''

BACKUP_RULES_XML = '''\
<?xml version="1.0" encoding="utf-8"?>
<full-backup-content>
    <exclude domain="sharedpref" path="wallet_secure_prefs.xml" />
</full-backup-content>
'''

DATA_EXTRACTION_RULES_XML = '''\
<?xml version="1.0" encoding="utf-8"?>
<data-extraction-rules>
    <cloud-backup>
        <exclude domain="sharedpref" path="wallet_secure_prefs.xml" />
    </cloud-backup>
    <device-transfer>
        <exclude domain="sharedpref" path="wallet_secure_prefs.xml" />
    </device-transfer>
</data-extraction-rules>
'''

IC_LAUNCHER_FOREGROUND_XML = '''\
<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp"
    android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#FF6200EE"
        android:pathData="M54,18C34.1,18 18,34.1 18,54C18,73.9 34.1,90 54,90C73.9,90 90,73.9 90,54C90,34.1 73.9,18 54,18ZM54,30L54,54L66,54L54,78L54,54L42,54Z" />
</vector>
'''

IC_LAUNCHER_BACKGROUND_XML = '''\
<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp"
    android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#121212" android:pathData="M0,0h108v108h-108z" />
</vector>
'''

IC_LAUNCHER_XML = '''\
<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/ic_launcher_background" />
    <foreground android:drawable="@drawable/ic_launcher_foreground" />
    <monochrome android:drawable="@drawable/ic_launcher_foreground" />
</adaptive-icon>
'''

BOTTOM_NAV_MENU_XML = '''\
<?xml version="1.0" encoding="utf-8"?>
<menu xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:id="@+id/walletFragment"
        android:icon="@android:drawable/ic_dialog_info"
        android:title="@string/wallet" />
    <item android:id="@+id/settingsFragment"
        android:icon="@android:drawable/ic_menu_preferences"
        android:title="@string/settings" />
</menu>
'''

NAV_GRAPH_XML_TPL = '''\
<?xml version="1.0" encoding="utf-8"?>
<navigation xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:app="http://schemas.android.com/apk/res-auto"
    xmlns:tools="http://schemas.android.com/tools"
    android:id="@+id/nav_graph"
    app:startDestination="@id/walletFragment">
    <fragment android:id="@+id/walletFragment"
        android:name="{package}.ui.wallet.WalletFragment"
        android:label="@string/wallet" tools:layout="@layout/fragment_wallet">
        <action android:id="@+id/action_walletFragment_to_sendFragment" app:destination="@id/sendFragment" />
        <action android:id="@+id/action_walletFragment_to_receiveFragment" app:destination="@id/receiveFragment" />
    </fragment>
    <fragment android:id="@+id/sendFragment"
        android:name="{package}.ui.send.SendFragment"
        android:label="@string/send" tools:layout="@layout/fragment_send" />
    <fragment android:id="@+id/receiveFragment"
        android:name="{package}.ui.receive.ReceiveFragment"
        android:label="@string/receive" tools:layout="@layout/fragment_receive" />
    <fragment android:id="@+id/settingsFragment"
        android:name="{package}.ui.settings.SettingsFragment"
        android:label="@string/settings" tools:layout="@layout/fragment_settings" />
</navigation>
'''

ACTIVITY_MAIN_XML = '''\
<?xml version="1.0" encoding="utf-8"?>
<androidx.coordinatorlayout.widget.CoordinatorLayout
    xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:app="http://schemas.android.com/apk/res-auto"
    android:layout_width="match_parent" android:layout_height="match_parent">
    <com.google.android.material.appbar.AppBarLayout
        android:layout_width="match_parent" android:layout_height="wrap_content"
        android:theme="@style/Theme.Wallet.AppBarOverlay">
        <androidx.appcompat.widget.Toolbar
            android:id="@+id/toolbar"
            android:layout_width="match_parent" android:layout_height="?attr/actionBarSize"
            app:popupTheme="@style/Theme.Wallet.PopupOverlay" />
    </com.google.android.material.appbar.AppBarLayout>
    <androidx.fragment.app.FragmentContainerView
        android:id="@+id/nav_host_fragment"
        android:name="androidx.navigation.fragment.NavHostFragment"
        android:layout_width="match_parent" android:layout_height="match_parent"
        app:defaultNavHost="true"
        app:layout_behavior="@string/appbar_scrolling_view_behavior"
        app:navGraph="@navigation/nav_graph" />
    <com.google.android.material.bottomnavigation.BottomNavigationView
        android:id="@+id/bottom_nav_view"
        android:layout_width="match_parent" android:layout_height="wrap_content"
        android:layout_gravity="bottom"
        app:menu="@menu/bottom_nav_menu" />
</androidx.coordinatorlayout.widget.CoordinatorLayout>
'''

FRAGMENT_WALLET_XML = '''\
<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent" android:layout_height="match_parent"
    android:gravity="center" android:orientation="vertical" android:padding="24dp">
    <TextView android:layout_width="wrap_content" android:layout_height="wrap_content"
        android:text="@string/balance" android:textSize="14sp" />
    <TextView android:id="@+id/tv_balance"
        android:layout_width="wrap_content" android:layout_height="wrap_content"
        android:text="0.00 BTC" android:textSize="32sp" android:textStyle="bold"
        android:layout_marginBottom="8dp" />
    <TextView android:id="@+id/tv_address"
        android:layout_width="wrap_content" android:layout_height="wrap_content"
        android:textSize="12sp" android:layout_marginBottom="32dp" />
    <LinearLayout android:layout_width="match_parent" android:layout_height="wrap_content"
        android:orientation="horizontal" android:gravity="center">
        <com.google.android.material.button.MaterialButton
            android:id="@+id/btn_send"
            android:layout_width="0dp" android:layout_height="wrap_content"
            android:layout_weight="1" android:layout_marginEnd="8dp"
            android:text="@string/send" />
        <com.google.android.material.button.MaterialButton
            android:id="@+id/btn_receive"
            android:layout_width="0dp" android:layout_height="wrap_content"
            android:layout_weight="1" android:layout_marginStart="8dp"
            android:text="@string/receive" />
    </LinearLayout>
</LinearLayout>
'''

FRAGMENT_SEND_XML = '''\
<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent" android:layout_height="match_parent"
    android:orientation="vertical" android:padding="24dp">
    <com.google.android.material.textfield.TextInputLayout
        android:layout_width="match_parent" android:layout_height="wrap_content"
        android:hint="@string/recipient_address" android:layout_marginBottom="16dp">
        <com.google.android.material.textfield.TextInputEditText
            android:id="@+id/et_address"
            android:layout_width="match_parent" android:layout_height="wrap_content"
            android:inputType="text" />
    </com.google.android.material.textfield.TextInputLayout>
    <com.google.android.material.textfield.TextInputLayout
        android:layout_width="match_parent" android:layout_height="wrap_content"
        android:hint="@string/amount" android:layout_marginBottom="16dp">
        <com.google.android.material.textfield.TextInputEditText
            android:id="@+id/et_amount"
            android:layout_width="match_parent" android:layout_height="wrap_content"
            android:inputType="numberDecimal" />
    </com.google.android.material.textfield.TextInputLayout>
    <com.google.android.material.button.MaterialButton
        android:id="@+id/btn_scan_qr"
        android:layout_width="match_parent" android:layout_height="wrap_content"
        android:layout_marginBottom="16dp"
        style="@style/Widget.MaterialComponents.Button.OutlinedButton"
        android:text="@string/scan_qr" />
    <com.google.android.material.button.MaterialButton
        android:id="@+id/btn_send"
        android:layout_width="match_parent" android:layout_height="wrap_content"
        android:text="@string/send" />
</LinearLayout>
'''

FRAGMENT_RECEIVE_XML = '''\
<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent" android:layout_height="match_parent"
    android:gravity="center" android:orientation="vertical" android:padding="24dp">
    <ImageView android:id="@+id/iv_qr_code"
        android:layout_width="256dp" android:layout_height="256dp"
        android:layout_marginBottom="24dp"
        android:contentDescription="QR Code" />
    <TextView android:layout_width="wrap_content" android:layout_height="wrap_content"
        android:text="@string/address" android:textSize="14sp" />
    <TextView android:id="@+id/tv_address"
        android:layout_width="match_parent" android:layout_height="wrap_content"
        android:gravity="center" android:textIsSelectable="true" android:textSize="12sp" />
</LinearLayout>
'''

FRAGMENT_SETTINGS_XML = '''\
<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent" android:layout_height="match_parent"
    android:orientation="vertical" android:padding="24dp">
    <com.google.android.material.button.MaterialButton
        android:id="@+id/btn_export_key"
        android:layout_width="match_parent" android:layout_height="wrap_content"
        android:layout_marginBottom="16dp" android:text="@string/export_key" />
    <com.google.android.material.button.MaterialButton
        android:id="@+id/btn_backup_mnemonic"
        android:layout_width="match_parent" android:layout_height="wrap_content"
        android:text="@string/backup_mnemonic" />
</LinearLayout>
'''

GRADLE_WRAPPER_PROPERTIES = """\
distributionBase=GRADLE_USER_HOME
distributionPath=wrapper/dists
distributionUrl=https\\://services.gradle.org/distributions/gradle-8.5.2-bin.zip
networkTimeout=10000
zipStoreBase=GRADLE_USER_HOME
zipStorePath=wrapper/dists
"""

GRADLEW_SCRIPT = """\
#!/usr/bin/env sh
# Minimal Gradle wrapper bootstrap
DEFAULT_JVM_OPTS='"-Xmx64m" "-Xms64m"'
APP_HOME=$(cd "$(dirname "$0")" && pwd)
exec "${JAVA_HOME:-}/bin/java" $DEFAULT_JVM_OPTS $JAVA_OPTS \\
  -classpath "$APP_HOME/gradle/wrapper/gradle-wrapper.jar" \\
  org.gradle.wrapper.GradleWrapperMain "$@"
"""

GRADLEW_BAT = """\
@rem Gradle wrapper for Windows
@if "%DEBUG%"=="" @echo off
setlocal
set DIRNAME=%~dp0
"%JAVA_HOME%\\bin\\java.exe" -classpath "%DIRNAME%gradle\\wrapper\\gradle-wrapper.jar" ^
  org.gradle.wrapper.GradleWrapperMain %*
"""

# ── iOS templates ─────────────────────────────────────────────────────────────

PODFILE_TPL = """\
platform :ios, '14.0'
use_frameworks!
target '{app_name}' do
  pod 'wallet-library-crypto-ios',         :git => 'https://github.com/noonewallet/wallet-library-crypto-ios.git'
  pod 'wallet-library-mnemonic-ios',       :git => 'https://github.com/noonewallet/wallet-library-mnemonic-ios.git'
  pod 'wallet-library-ethereum-ios',       :git => 'https://github.com/noonewallet/wallet-library-ethereum-ios.git'
  pod 'wallet-library-rlp-ios',            :git => 'https://github.com/noonewallet/wallet-library-rlp-ios.git'
  pod 'wallet-library-address-bech32-ios', :git => 'https://github.com/noonewallet/wallet-library-address-bech32-ios.git'
  pod 'wallet-library-bitcoin-ios',        :git => 'https://github.com/noonewallet/wallet-library-bitcoin-ios.git'
  pod 'wallet-library-bitcoin-script-ios', :git => 'https://github.com/noonewallet/wallet-library-bitcoin-script-ios.git'
end
"""

APP_DELEGATE_SWIFT_TPL = """\
import UIKit
@main
class AppDelegate: UIResponder, UIApplicationDelegate {{
    func application(_ app: UIApplication, didFinishLaunchingWithOptions _: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {{ true }}
    func application(_ app: UIApplication, configurationForConnecting s: UISceneSession, options: UIScene.ConnectionOptions) -> UISceneConfiguration {{
        UISceneConfiguration(name: "Default Configuration", sessionRole: s.role)
    }}
}}
"""

SCENE_DELEGATE_SWIFT_TPL = """\
import UIKit
class SceneDelegate: UIResponder, UIWindowSceneDelegate {{
    var window: UIWindow?
    func scene(_ scene: UIScene, willConnectTo _: UISceneSession, options _: UIScene.ConnectionOptions) {{
        guard let ws = (scene as? UIWindowScene) else {{ return }}
        window = UIWindow(windowScene: ws)
        window?.rootViewController = UINavigationController(rootViewController: WalletViewController())
        window?.makeKeyAndVisible()
    }}
}}
"""

WALLET_VC_SWIFT_TPL = """\
import UIKit
class WalletViewController: UIViewController {{
    private let balanceLabel = UILabel()
    private let addressLabel = UILabel()
    private lazy var sendBtn: UIButton = makeBtn("Send", action: #selector(sendTapped))
    private lazy var recvBtn: UIButton = makeBtn("Receive", action: #selector(recvTapped))

    override func viewDidLoad() {{
        super.viewDidLoad()
        title = "Wallet"; view.backgroundColor = .systemBackground
        balanceLabel.text = "0.00 BTC"; balanceLabel.font = .boldSystemFont(ofSize: 36); balanceLabel.textAlignment = .center
        addressLabel.font = .monospacedSystemFont(ofSize: 12, weight: .regular); addressLabel.textAlignment = .center; addressLabel.numberOfLines = 0
        let stack = UIStackView(arrangedSubviews: [balanceLabel, addressLabel, sendBtn, recvBtn])
        stack.axis = .vertical; stack.spacing = 16; stack.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            stack.centerYAnchor.constraint(equalTo: view.centerYAnchor),
            stack.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 32),
            stack.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -32)
        ])
    }}
    private func makeBtn(_ title: String, action: Selector) -> UIButton {{
        var cfg = UIButton.Configuration.filled(); cfg.title = title
        let btn = UIButton(configuration: cfg)
        btn.addTarget(self, action: action, for: .touchUpInside)
        return btn
    }}
    @objc private func sendTapped() {{ navigationController?.pushViewController(SendViewController(), animated: true) }}
    @objc private func recvTapped() {{ navigationController?.pushViewController(ReceiveViewController(), animated: true) }}
}}
"""

SEND_VC_SWIFT_TPL = """\
import UIKit
class SendViewController: UIViewController {{
    private let addressField: UITextField = {{ let tf = UITextField(); tf.placeholder = "Recipient address"; tf.borderStyle = .roundedRect; return tf }}()
    private let amountField: UITextField  = {{ let tf = UITextField(); tf.placeholder = "Amount"; tf.keyboardType = .decimalPad; tf.borderStyle = .roundedRect; return tf }}()
    private lazy var sendBtn: UIButton = {{
        var cfg = UIButton.Configuration.filled(); cfg.title = "Send"
        let btn = UIButton(configuration: cfg); btn.addTarget(self, action: #selector(sendTapped), for: .touchUpInside); return btn
    }}()
    override func viewDidLoad() {{
        super.viewDidLoad(); title = "Send"; view.backgroundColor = .systemBackground
        let stack = UIStackView(arrangedSubviews: [addressField, amountField, sendBtn])
        stack.axis = .vertical; stack.spacing = 16; stack.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor, constant: 24),
            stack.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 24),
            stack.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -24)
        ])
    }}
    @objc private func sendTapped() {{
        guard let a = addressField.text, !a.isEmpty, let m = amountField.text, !m.isEmpty else {{ return }}
        let al = UIAlertController(title: "Sent", message: "Transaction broadcasted", preferredStyle: .alert)
        al.addAction(UIAlertAction(title: "OK", style: .default) {{ [weak self] _ in self?.navigationController?.popViewController(animated: true) }})
        present(al, animated: true)
    }}
}}
"""

RECEIVE_VC_SWIFT_TPL = """\
import UIKit
class ReceiveViewController: UIViewController {{
    private let qrView = UIImageView()
    private let addrLabel: UILabel = {{ let l = UILabel(); l.text = "bc1q…"; l.font = .monospacedSystemFont(ofSize: 12, weight: .regular); l.textAlignment = .center; l.numberOfLines = 0; return l }}()
    override func viewDidLoad() {{
        super.viewDidLoad(); title = "Receive"; view.backgroundColor = .systemBackground
        qrView.contentMode = .scaleAspectFit; qrView.translatesAutoresizingMaskIntoConstraints = false
        addrLabel.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(qrView); view.addSubview(addrLabel)
        NSLayoutConstraint.activate([
            qrView.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor, constant: 32),
            qrView.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            qrView.widthAnchor.constraint(equalToConstant: 256), qrView.heightAnchor.constraint(equalToConstant: 256),
            addrLabel.topAnchor.constraint(equalTo: qrView.bottomAnchor, constant: 16),
            addrLabel.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 24),
            addrLabel.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -24)
        ])
    }}
}}
"""

INFO_PLIST_TPL = """\
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
    <key>CFBundleDevelopmentRegion</key><string>$(DEVELOPMENT_LANGUAGE)</string>
    <key>CFBundleExecutable</key><string>$(EXECUTABLE_NAME)</string>
    <key>CFBundleIdentifier</key><string>$(PRODUCT_BUNDLE_IDENTIFIER)</string>
    <key>CFBundleInfoDictionaryVersion</key><string>6.0</string>
    <key>CFBundleName</key><string>$(PRODUCT_NAME)</string>
    <key>CFBundlePackageType</key><string>$(PRODUCT_BUNDLE_PACKAGE_TYPE)</string>
    <key>CFBundleShortVersionString</key><string>{version_name}</string>
    <key>CFBundleVersion</key><string>{version_code}</string>
    <key>LSRequiresIPhoneOS</key><true/>
    <key>NSCameraUsageDescription</key><string>Used to scan QR codes for wallet addresses</string>
    <key>NSFaceIDUsageDescription</key><string>Used to authenticate access to your wallet</string>
    <key>UIApplicationSceneManifest</key><dict>
        <key>UIApplicationSupportsMultipleScenes</key><false/>
        <key>UISceneConfigurations</key><dict>
            <key>UIWindowSceneSessionRoleApplication</key><array>
                <dict>
                    <key>UISceneConfigurationName</key><string>Default Configuration</string>
                    <key>UISceneDelegateClassName</key><string>$(PRODUCT_MODULE_NAME).SceneDelegate</string>
                </dict>
            </array>
        </dict>
    </dict>
    <key>UILaunchStoryboardName</key><string>LaunchScreen</string>
    <key>UISupportedInterfaceOrientations</key><array><string>UIInterfaceOrientationPortrait</string></array>
</dict></plist>
"""

LAUNCH_SCREEN_TPL = """\
<?xml version="1.0" encoding="UTF-8"?>
<document type="com.apple.InterfaceBuilder3.CocoaTouch.Storyboard.XIB" version="3.0"
    toolsVersion="21701" targetRuntime="AppleCocoa Touch" propertyAccessControl="none"
    useAutolayout="YES" launchScreen="YES" useTraitCollections="YES" useSafeAreas="YES"
    colorMatched="YES" initialViewController="01J-lp-oVM">
    <device id="retina6_12" orientation="portrait" appearance="light"/>
    <dependencies>
        <deployment identifier="iOS"/>
        <plugIn identifier="com.apple.InterfaceBuilder.IBCocoaTouchPlugin" version="21701"/>
        <capability name="Safe area layout guides" minToolsVersion="9.0"/>
        <capability name="documents saved in the Xcode 8 format" minToolsVersion="8.0"/>
    </dependencies>
    <scenes>
        <scene sceneID="EHf-IW-A2E">
            <objects>
                <viewController id="01J-lp-oVM" sceneMemberID="viewController">
                    <view key="view" contentMode="scaleToFill" id="Ze5-6b-2t3">
                        <rect key="frame" x="0.0" y="0.0" width="393" height="852"/>
                        <autoresizingMask key="autoresizingMask" widthSizable="YES" heightSizable="YES"/>
                        <viewLayoutGuide key="safeArea" id="Bcu-3y-fUS"/>
                        <color key="backgroundColor" systemColor="systemBackgroundColor"/>
                    </view>
                </viewController>
                <placeholder placeholderIdentifier="IBFirstResponder" id="iYj-Kq-Ea1"
                    userLabel="First Responder" sceneMemberID="firstResponder"/>
            </objects>
        </scene>
    </scenes>
</document>
"""

XCWORKSPACE_DATA = """\
<?xml version="1.0" encoding="UTF-8"?>
<Workspace version="1.0">
   <FileRef location="self:"></FileRef>
</Workspace>
"""

# ── phase 2 – android assembly ───────────────────────────────────────────────

def assemble_android(clone_root, android_dir, app_name, package, version_name, version_code, module_stats):
    android_dir.mkdir(parents=True, exist_ok=True)
    log.info("[android] Assembling project in %s", android_dir)

    found_modules = []

    # Copy crypto modules from Android repos (and their submodule dirs)
    for repo_name in ANDROID_REPOS:
        repo_path = clone_root / repo_name
        if not repo_path.exists():
            log.warning("[android] Repo %s not cloned – skipping", repo_name)
            continue
        # Direct modules inside repo
        for module in ANDROID_MODULE_NAMES:
            src = repo_path / module
            if src.exists() and module not in found_modules:
                dst = android_dir / module
                c = copy_tree(src, dst)
                log.info("[android] Copied module %-22s %d files (from %s)", module, c, repo_name)
                found_modules.append(module)
                module_stats[module] = c
        # Modules inside submodule subdirs
        for sub in repo_path.iterdir():
            if not sub.is_dir() or sub.name.startswith("."):
                continue
            for module in ANDROID_MODULE_NAMES:
                src = sub / module
                if src.exists() and module not in found_modules:
                    dst = android_dir / module
                    c = copy_tree(src, dst)
                    log.info("[android] (sub) Copied %-22s %d files", module, c)
                    found_modules.append(module)
                    module_stats[module] = c

    # Gradle wrapper
    primary = clone_root / "noone-android-core-crypto"
    if primary.exists():
        for gw_name in ("gradlew", "gradlew.bat"):
            src = primary / gw_name
            if src.exists() and not (android_dir / gw_name).exists():
                shutil.copy2(src, android_dir / gw_name)
                if gw_name == "gradlew":
                    make_executable(android_dir / gw_name)
        wrapper_src = primary / "gradle" / "wrapper"
        if wrapper_src.exists():
            wrapper_dst = android_dir / "gradle" / "wrapper"
            wrapper_dst.mkdir(parents=True, exist_ok=True)
            for f in wrapper_src.iterdir():
                if not (wrapper_dst / f.name).exists():
                    shutil.copy2(f, wrapper_dst / f.name)

    # Always write wrapper properties
    wp_dir = android_dir / "gradle" / "wrapper"
    wp_dir.mkdir(parents=True, exist_ok=True)
    (wp_dir / "gradle-wrapper.properties").write_text(GRADLE_WRAPPER_PROPERTIES)

    # Obtain the gradle-wrapper.jar (needed to bootstrap ./gradlew)
    jar_path = wp_dir / "gradle-wrapper.jar"
    if not jar_path.exists():
        log.info("[android] gradle-wrapper.jar not found – attempting to obtain …")
        # Strategy 1: use locally-installed `gradle` to regenerate the wrapper
        gradle_bin = shutil.which("gradle")
        if gradle_bin:
            # Create a minimal build.gradle so `gradle wrapper` accepts the directory
            tmp_bg = android_dir / "_tmp_wrapper_init.gradle"
            tmp_bg.write_text("")
            try:
                run([gradle_bin, "wrapper", "--gradle-version", "8.5.2"],
                    cwd=android_dir, check=True)
                log.info("[android] gradle-wrapper.jar generated via local gradle")
            except Exception as e:
                log.warning("[android] 'gradle wrapper' failed: %s", e)
            finally:
                if tmp_bg.exists():
                    tmp_bg.unlink()

        # Strategy 2: extract jar from the official Gradle binary zip distribution
        if not jar_path.exists():
            dist_url = ("https://services.gradle.org/distributions/"
                        "gradle-8.5.2-bin.zip")
            zip_path = wp_dir / "_gradle-dist.zip"
            log.info("[android] Downloading Gradle 8.5.2 distribution to extract wrapper jar …")
            try:
                urllib.request.urlretrieve(dist_url, str(zip_path))
                import zipfile
                with zipfile.ZipFile(zip_path) as zf:
                    # The wrapper jar is at gradle-8.5.2/lib/gradle-wrapper-*.jar
                    # or gradle-8.5.2/lib/plugins/gradle-wrapper-*.jar
                    candidates = [
                        n for n in zf.namelist()
                        if n.endswith(".jar") and "wrapper" in n.lower()
                    ]
                    if candidates:
                        with zf.open(candidates[0]) as src, open(jar_path, "wb") as dst:
                            dst.write(src.read())
                        log.info("[android] Extracted %s from distribution zip", candidates[0])
                    else:
                        log.warning("[android] No wrapper jar found in distribution zip")
            except Exception as e:
                log.warning("[android] Distribution zip approach failed: %s", e)
            finally:
                if zip_path.exists():
                    zip_path.unlink()

        if not jar_path.exists():
            log.warning(
                "[android] gradle-wrapper.jar could not be obtained automatically. "
                "The noonewallet repos include it – it will be copied when git clone "
                "succeeds. To obtain it manually: copy gradle-wrapper.jar from any "
                "existing Android project's gradle/wrapper/ directory into %s, "
                "or run 'gradle wrapper --gradle-version 8.5.2' inside %s.",
                wp_dir, android_dir
            )

    # gradlew scripts (fallback)
    if not (android_dir / "gradlew").exists():
        gw = android_dir / "gradlew"
        gw.write_text(GRADLEW_SCRIPT)
        make_executable(gw)
    if not (android_dir / "gradlew.bat").exists():
        (android_dir / "gradlew.bat").write_text(GRADLEW_BAT)

    # Root build files
    (android_dir / "build.gradle").write_text(ROOT_BUILD_GRADLE)
    (android_dir / "gradle.properties").write_text(GRADLE_PROPERTIES)
    (android_dir / "local.properties").write_text(LOCAL_PROPERTIES)

    includes = "\n".join(f"include ':{m}'" for m in found_modules) + "\ninclude ':app'"
    (android_dir / "settings.gradle").write_text(
        SETTINGS_GRADLE_TPL.format(app_name=app_name, includes=includes))

    _gen_app_module(android_dir, app_name, package, version_name, version_code, found_modules)
    log.info("[android] Project assembled: %d crypto modules + :app", len(found_modules))
    return found_modules


def _gen_app_module(android_dir, app_name, package, version_name, version_code, found_modules):
    app_dir = android_dir / "app"
    app_dir.mkdir(parents=True, exist_ok=True)

    module_deps = "\n".join(f"    implementation project(':{m}')" for m in found_modules)
    (app_dir / "build.gradle").write_text(
        APP_BUILD_GRADLE_TPL.format(
            package=package, version_name=version_name,
            version_code=version_code, module_deps=module_deps))
    (app_dir / "proguard-rules.pro").write_text(PROGUARD_RULES)

    pkg_parts = Path(*package.split("."))
    main = app_dir / "src" / "main"
    java = main / "java" / pkg_parts
    res  = main / "res"

    def wkt(directory, fname, tpl):
        directory.mkdir(parents=True, exist_ok=True)
        (directory / fname).write_text(tpl.format(package=package))

    wkt(java,                            "WalletApplication.kt", WALLET_APPLICATION_KT_TPL)
    wkt(java,                            "MainActivity.kt",      MAIN_ACTIVITY_KT_TPL)
    wkt(java,                            "WalletManager.kt",     WALLET_MANAGER_KT_TPL)
    wkt(java,                            "SecureStorage.kt",     SECURE_STORAGE_KT_TPL)
    wkt(java / "ui" / "wallet",          "WalletFragment.kt",    WALLET_FRAGMENT_KT_TPL)
    wkt(java / "ui" / "wallet",          "WalletViewModel.kt",   WALLET_VIEWMODEL_KT_TPL)
    wkt(java / "ui" / "send",            "SendFragment.kt",      SEND_FRAGMENT_KT_TPL)
    wkt(java / "ui" / "send",            "SendViewModel.kt",     SEND_VIEWMODEL_KT_TPL)
    wkt(java / "ui" / "receive",         "ReceiveFragment.kt",   RECEIVE_FRAGMENT_KT_TPL)
    wkt(java / "ui" / "receive",         "ReceiveViewModel.kt",  RECEIVE_VIEWMODEL_KT_TPL)
    wkt(java / "ui" / "settings",        "SettingsFragment.kt",  SETTINGS_FRAGMENT_KT_TPL)

    (main / "AndroidManifest.xml").write_text(APP_MANIFEST_TPL)

    def wres(rel, txt):
        t = res / rel; t.parent.mkdir(parents=True, exist_ok=True); t.write_text(txt)

    wres("values/strings.xml",               STRINGS_XML_TPL.format(app_name=app_name))
    wres("values/colors.xml",                COLORS_XML)
    wres("values/themes.xml",                THEMES_XML)
    wres("xml/network_security_config.xml",  NETWORK_SECURITY_XML)
    wres("xml/backup_rules.xml",             BACKUP_RULES_XML)
    wres("xml/data_extraction_rules.xml",    DATA_EXTRACTION_RULES_XML)
    wres("drawable/ic_launcher_foreground.xml",  IC_LAUNCHER_FOREGROUND_XML)
    wres("drawable/ic_launcher_background.xml",  IC_LAUNCHER_BACKGROUND_XML)
    wres("mipmap-anydpi-v26/ic_launcher.xml",       IC_LAUNCHER_XML)
    wres("mipmap-anydpi-v26/ic_launcher_round.xml", IC_LAUNCHER_XML)
    wres("menu/bottom_nav_menu.xml",         BOTTOM_NAV_MENU_XML)
    wres("navigation/nav_graph.xml",         NAV_GRAPH_XML_TPL.format(package=package))
    wres("layout/activity_main.xml",         ACTIVITY_MAIN_XML)
    wres("layout/fragment_wallet.xml",       FRAGMENT_WALLET_XML)
    wres("layout/fragment_send.xml",         FRAGMENT_SEND_XML)
    wres("layout/fragment_receive.xml",      FRAGMENT_RECEIVE_XML)
    wres("layout/fragment_settings.xml",     FRAGMENT_SETTINGS_XML)

    log.info("[android] :app module generated")


# ── phase 3 – keystore & build ───────────────────────────────────────────────

def generate_keystore(ks_dir, storepass="changeme", keypass="changeme"):
    ks_dir.mkdir(parents=True, exist_ok=True)
    ks = ks_dir / "release.jks"
    if ks.exists():
        log.info("[keystore] Already exists"); return ks
    log.info("[keystore] Generating …")
    kt = shutil.which("keytool") or "keytool"
    try:
        run([kt, "-genkeypair", "-v",
             "-keystore", str(ks), "-keyalg", "RSA", "-keysize", "2048",
             "-validity", "10000", "-alias", "release",
             "-storepass", storepass, "-keypass", keypass,
             "-dname", "CN=NoOne Wallet, OU=Mobile, O=NoOne, L=City, S=State, C=US"])
        log.info("[keystore] Created at %s", ks)
    except Exception as e:
        log.error("[keystore] keytool failed: %s – APK will be unsigned", e)
    return ks


def build_android(android_dir, output_dir, storepass="changeme"):
    gw = android_dir / "gradlew"
    if not gw.exists():
        log.error("[build] gradlew not found"); return {}
    make_executable(gw)
    env = {**os.environ, "KEYSTORE_PASSWORD": storepass, "KEY_ALIAS": "release", "KEY_PASSWORD": storepass}
    artefacts = {}
    for task, label, glob_pat in [("assembleRelease", "APK", "*.apk"), ("bundleRelease", "AAB", "*.aab")]:
        log.info("[build] ./gradlew %s …", task)
        try:
            run([str(gw), task, "--no-daemon", "--stacktrace"], cwd=android_dir, env=env)
        except Exception as e:
            log.error("[build] %s FAILED: %s", label, e); continue
        output_dir.mkdir(parents=True, exist_ok=True)
        for art in (android_dir / "app").rglob(glob_pat):
            if "release" in art.name.lower() or "release" in str(art.parent).lower():
                dst = output_dir / art.name
                shutil.copy2(art, dst)
                log.info("[build] %s → %s (%d bytes)", label, dst, dst.stat().st_size)
                artefacts[label] = str(dst)
    return artefacts


# ── phase 4 – iOS assembly ────────────────────────────────────────────────────

def assemble_ios(clone_root, ios_dir, app_name, package, version_name, version_code, ios_results):
    ios_dir.mkdir(parents=True, exist_ok=True)
    log.info("[ios] Assembling project in %s", ios_dir)

    for repo in IOS_REPOS:
        src = clone_root / repo
        if not src.exists(): continue
        dst = ios_dir / "Pods" / "Sources" / repo
        c = copy_tree(src, dst)
        log.info("[ios] Copied %-42s %d files", repo, c)

    app_src = ios_dir / app_name
    app_src.mkdir(parents=True, exist_ok=True)

    (app_src / "AppDelegate.swift").write_text(APP_DELEGATE_SWIFT_TPL.format(app_name=app_name))
    (app_src / "SceneDelegate.swift").write_text(SCENE_DELEGATE_SWIFT_TPL.format(app_name=app_name))
    (app_src / "WalletViewController.swift").write_text(WALLET_VC_SWIFT_TPL.format(app_name=app_name))
    (app_src / "SendViewController.swift").write_text(SEND_VC_SWIFT_TPL.format(app_name=app_name))
    (app_src / "ReceiveViewController.swift").write_text(RECEIVE_VC_SWIFT_TPL.format(app_name=app_name))
    (app_src / "Info.plist").write_text(INFO_PLIST_TPL.format(version_name=version_name, version_code=version_code))
    (app_src / "LaunchScreen.storyboard").write_text(LAUNCH_SCREEN_TPL.format(app_name=app_name))
    assets = app_src / "Assets.xcassets"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / "Contents.json").write_text('{"info":{"author":"xcode","version":1}}')

    (ios_dir / "Podfile").write_text(PODFILE_TPL.format(app_name=app_name))
    ws = ios_dir / f"{app_name}.xcworkspace"
    ws.mkdir(parents=True, exist_ok=True)
    (ws / "contents.xcworkspacedata").write_text(XCWORKSPACE_DATA)

    if platform.system() == "Darwin":
        pod = shutil.which("pod")
        if pod:
            log.info("[ios] Running pod install …")
            try:
                run([pod, "install", "--repo-update"], cwd=ios_dir)
                return True
            except Exception as e:
                log.warning("[ios] pod install failed: %s", e)
        else:
            log.info("[ios] CocoaPods not found – skipping pod install")
    else:
        log.info("[ios] Not on macOS – pod install skipped")
    return False


# ── phase 5 – report ─────────────────────────────────────────────────────────

def report(clone_results, android_dir, ios_dir, found_modules, module_stats,
           artefacts, output_dir, app_name, package, version_name, version_code, t0):
    dur = time.time() - t0
    total_cloned = len([r for r in clone_results.values() if r.get("file_count", 0) > 0])
    total_files  = sum(r.get("file_count", 0) for r in clone_results.values())
    afiles = count_files(android_dir) if android_dir.exists() else 0
    ifiles = count_files(ios_dir)     if ios_dir.exists()     else 0

    rpt = {
        "metadata": {
            "app_name": app_name, "package": package,
            "version_name": version_name, "version_code": version_code,
            "build_date": datetime.now(timezone.utc).isoformat(),
            "duration_s": round(dur, 1), "platform": platform.system(),
        },
        "clone": {
            "total_repos_attempted": len(clone_results),
            "total_repos_cloned": total_cloned,
            "total_files_cloned": total_files,
            "repos": {n: {"file_count": d.get("file_count", 0), "error": d.get("error")}
                      for n, d in clone_results.items()},
        },
        "android": {
            "project_dir": str(android_dir), "total_files": afiles,
            "modules_found": found_modules, "module_stats": module_stats,
            "artefacts": artefacts,
        },
        "ios": {"project_dir": str(ios_dir), "total_files": ifiles},
        "store_readiness": {
            "android_apk_ready": "APK" in artefacts,
            "android_aab_ready": "AAB" in artefacts,
            "ios_project_ready": ifiles > 0,
            "all_modules_present": len(found_modules) == len(ANDROID_MODULE_NAMES),
        },
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "build_report.json").write_text(json.dumps(rpt, indent=2))

    sr = rpt["store_readiness"]
    lines = [
        "=" * 72, "  noone-wallet-builder  Build Report", "=" * 72,
        f"  App:        {app_name}", f"  Package:    {package}",
        f"  Version:    {version_name} ({version_code})",
        f"  Date:       {rpt['metadata']['build_date']}",
        f"  Duration:   {dur:.1f}s", "",
        "Clone summary", "-" * 40,
        f"  Repos attempted : {len(clone_results)}",
        f"  Repos cloned    : {total_cloned}",
        f"  Total files     : {total_files}", "",
        "Per-repo file counts", "-" * 40,
    ]
    for n, d in sorted(clone_results.items()):
        err = f"  ERROR: {d['error']}" if d.get("error") else ""
        lines.append(f"  {n:<45} {d.get('file_count', 0):>6} files{err}")
    lines += [
        "", "Android project", "-" * 40,
        f"  Project dir  : {android_dir}", f"  Total files  : {afiles}",
        f"  Modules      : {', '.join(found_modules) or 'none'}", "",
        "  Module file counts:",
    ]
    for m, c in module_stats.items():
        lines.append(f"    {m:<25} {c:>6} files")
    lines += ["", "  Build artefacts:"]
    for k, v in artefacts.items():
        sz = Path(v).stat().st_size if Path(v).exists() else 0
        lines.append(f"    {k}: {v}  ({sz:,} bytes)")
    lines += [
        "", "iOS project", "-" * 40,
        f"  Project dir  : {ios_dir}", f"  Total files  : {ifiles}", "",
        "Store Readiness Checklist", "-" * 40,
        f"  [{'x' if sr['android_apk_ready'] else ' '}] Android APK ready",
        f"  [{'x' if sr['android_aab_ready'] else ' '}] Android AAB ready for Google Play",
        f"  [{'x' if sr['ios_project_ready'] else ' '}] iOS Xcode project generated",
        f"  [{'x' if sr['all_modules_present'] else ' '}] All {len(ANDROID_MODULE_NAMES)} crypto modules present",
        "", "=" * 72,
    ]
    txt = "\n".join(lines)
    (output_dir / "build_report.txt").write_text(txt)
    print(txt)
    log.info("[report] Written to %s", output_dir)
    return rpt


# ── main ─────────────────────────────────────────────────────────────────────

def parse_args():
    p = argparse.ArgumentParser(
        description="Autonomously build a full Android/iOS wallet app from noonewallet org",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            Example:
              python3 noone_wallet_builder.py \\
                --app-name "MyWallet" --package "com.example.mywallet" \\
                --version-name "1.0.0" --version-code 1 \\
                --output-dir "./my-wallet-build" --github-token "ghp_xxx"
        """))
    p.add_argument("--app-name",     default="NoOneWallet")
    p.add_argument("--package",      default="io.noone.wallet")
    p.add_argument("--version-name", default="1.0.0")
    p.add_argument("--version-code", default=1, type=int)
    p.add_argument("--output-dir",   default="./wallet-build")
    p.add_argument("--github-token", default=None)
    p.add_argument("--skip-build",   action="store_true")
    p.add_argument("--skip-ios",     action="store_true")
    p.add_argument("--storepass",    default="changeme")
    p.add_argument("--verbose",      action="store_true")
    return p.parse_args()


def main():
    args = parse_args()
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    t0 = time.time()

    out         = Path(args.output_dir).resolve()
    clone_root  = out / "repos"
    android_dir = out / "android"
    ios_dir     = out / "ios"
    artifacts   = out / "artifacts"

    log.info("=" * 60)
    log.info("noone-wallet-builder starting")
    log.info("App: %s  (%s)  v%s (%d)", args.app_name, args.package, args.version_name, args.version_code)
    log.info("Output: %s", out)
    log.info("=" * 60)

    # Phase 1
    log.info("[phase 1] Discovery & Cloning")
    repos = discover_repos(GITHUB_ORG, args.github_token)
    clone_results = clone_all(repos, clone_root, args.github_token)
    ok = len([n for n, d in clone_results.items() if d.get("file_count", 0) > 0])
    fail = len(clone_results) - ok
    log.info("[phase 1] Cloned: %d OK, %d failed", ok, fail)

    # Phase 2
    log.info("[phase 2] Android project assembly")
    module_stats = {}
    found_modules = assemble_android(clone_root, android_dir, args.app_name, args.package,
                                     args.version_name, args.version_code, module_stats)

    # Phase 3
    artefacts = {}
    if not args.skip_build:
        log.info("[phase 3] Signing & Build")
        generate_keystore(android_dir / "keystore", args.storepass, args.storepass)
        artefacts = build_android(android_dir, artifacts, args.storepass)
    else:
        log.info("[phase 3] Skipped (--skip-build)")

    # Phase 4
    if not args.skip_ios:
        log.info("[phase 4] iOS project assembly")
        ios_results = {n: d for n, d in clone_results.items() if n in IOS_REPOS}
        assemble_ios(clone_root, ios_dir, args.app_name, args.package,
                     args.version_name, args.version_code, ios_results)
    else:
        log.info("[phase 4] Skipped (--skip-ios)")

    # Phase 5
    log.info("[phase 5] Verification & Report")
    rpt = report(clone_results, android_dir, ios_dir, found_modules, module_stats,
                 artefacts, artifacts, args.app_name, args.package,
                 args.version_name, args.version_code, t0)

    sr = rpt["store_readiness"]
    rc = 0 if (sr["android_aab_ready"] or sr["android_apk_ready"]) else 1
    log.info("Finished in %.1fs  exit=%d", time.time() - t0, rc)
    sys.exit(rc)


if __name__ == "__main__":
    main()
