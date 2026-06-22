package com.noone.wallet.domain.repository

import com.noone.wallet.domain.model.Asset
import com.noone.wallet.domain.model.Wallet
import com.noone.wallet.util.Result
import kotlinx.coroutines.flow.Flow

interface WalletRepository {
    fun getWallet(): Flow<Wallet?>
    suspend fun createWallet(name: String, password: String): Result<Wallet>
    suspend fun importWallet(seedPhrase: String, password: String): Result<Wallet>
    fun getAssets(): Flow<List<Asset>>
    suspend fun refreshAssets(): Result<Unit>
    suspend fun getTotalBalanceUsd(): Result<Double>
}
