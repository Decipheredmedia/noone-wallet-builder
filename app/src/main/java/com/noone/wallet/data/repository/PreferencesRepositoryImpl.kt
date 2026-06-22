package com.noone.wallet.data.repository

import com.noone.wallet.data.local.preferences.UserPreferencesDataStore
import com.noone.wallet.domain.repository.PreferencesRepository
import kotlinx.coroutines.flow.Flow
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class PreferencesRepositoryImpl @Inject constructor(
    private val dataStore: UserPreferencesDataStore,
) : PreferencesRepository {

    override val isWalletCreated: Flow<Boolean> = dataStore.isWalletCreated
    override val displayCurrency: Flow<String> = dataStore.displayCurrency
    override val isBiometricEnabled: Flow<Boolean> = dataStore.isBiometricEnabled

    override suspend fun setWalletCreated(created: Boolean) = dataStore.setWalletCreated(created)
    override suspend fun setDisplayCurrency(currency: String) = dataStore.setDisplayCurrency(currency)
    override suspend fun setBiometricEnabled(enabled: Boolean) = dataStore.setBiometricEnabled(enabled)
}
