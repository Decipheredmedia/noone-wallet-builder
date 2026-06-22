package com.noone.wallet

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import com.noone.wallet.data.local.preferences.UserPreferencesDataStore
import com.noone.wallet.presentation.navigation.WalletNavGraph
import com.noone.wallet.presentation.theme.NooneWalletTheme
import dagger.hilt.android.AndroidEntryPoint
import javax.inject.Inject

@AndroidEntryPoint
class MainActivity : ComponentActivity() {

    @Inject
    lateinit var userPreferencesDataStore: UserPreferencesDataStore

    override fun onCreate(savedInstanceState: Bundle?) {
        val splashScreen = installSplashScreen()
        super.onCreate(savedInstanceState)

        // Keep splash visible until preferences are loaded
        splashScreen.setKeepOnScreenCondition { false }

        enableEdgeToEdge()

        setContent {
            val isWalletCreated by userPreferencesDataStore.isWalletCreated.collectAsState(initial = false)
            NooneWalletTheme {
                WalletNavGraph(startWithOnboarding = !isWalletCreated)
            }
        }
    }
}
