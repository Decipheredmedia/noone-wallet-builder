package com.noone.wallet.data.local.preferences

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import com.noone.wallet.util.Constants
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import javax.inject.Inject
import javax.inject.Singleton

private val Context.dataStore: DataStore<Preferences> by preferencesDataStore(
    name = Constants.USER_PREFERENCES_FILE,
)

@Singleton
class UserPreferencesDataStore @Inject constructor(
    @ApplicationContext private val context: Context,
) {
    private object Keys {
        val IS_WALLET_CREATED = booleanPreferencesKey("is_wallet_created")
        val DISPLAY_CURRENCY = stringPreferencesKey("display_currency")
        val IS_BIOMETRIC_ENABLED = booleanPreferencesKey("is_biometric_enabled")
    }

    val isWalletCreated: Flow<Boolean> = context.dataStore.data.map { prefs ->
        prefs[Keys.IS_WALLET_CREATED] ?: false
    }

    val displayCurrency: Flow<String> = context.dataStore.data.map { prefs ->
        prefs[Keys.DISPLAY_CURRENCY] ?: "USD"
    }

    val isBiometricEnabled: Flow<Boolean> = context.dataStore.data.map { prefs ->
        prefs[Keys.IS_BIOMETRIC_ENABLED] ?: false
    }

    suspend fun setWalletCreated(created: Boolean) {
        context.dataStore.edit { it[Keys.IS_WALLET_CREATED] = created }
    }

    suspend fun setDisplayCurrency(currency: String) {
        context.dataStore.edit { it[Keys.DISPLAY_CURRENCY] = currency }
    }

    suspend fun setBiometricEnabled(enabled: Boolean) {
        context.dataStore.edit { it[Keys.IS_BIOMETRIC_ENABLED] = enabled }
    }
}
