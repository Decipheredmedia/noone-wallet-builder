package com.noone.wallet.domain.repository

import kotlinx.coroutines.flow.Flow

interface PreferencesRepository {
    val isWalletCreated: Flow<Boolean>
    val displayCurrency: Flow<String>
    val isBiometricEnabled: Flow<Boolean>
    suspend fun setWalletCreated(created: Boolean)
    suspend fun setDisplayCurrency(currency: String)
    suspend fun setBiometricEnabled(enabled: Boolean)
}
