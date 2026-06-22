package com.noone.wallet.data.repository

import com.noone.wallet.data.local.dao.WalletDao
import com.noone.wallet.data.local.entity.AssetEntity
import com.noone.wallet.data.local.entity.WalletEntity
import com.noone.wallet.data.remote.api.CryptoApiService
import com.noone.wallet.domain.model.Asset
import com.noone.wallet.domain.model.Wallet
import com.noone.wallet.domain.repository.WalletRepository
import com.noone.wallet.util.Result
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import timber.log.Timber
import java.math.BigDecimal
import java.util.UUID
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class WalletRepositoryImpl @Inject constructor(
    private val walletDao: WalletDao,
    private val apiService: CryptoApiService,
) : WalletRepository {

    override fun getWallet(): Flow<Wallet?> = walletDao.getWallet().map { it?.toDomain() }

    override suspend fun createWallet(name: String, password: String): Result<Wallet> {
        return try {
            // In production: generate mnemonic, derive keys, encrypt with password
            val walletId = UUID.randomUUID().toString()
            val mockAddress = "0x" + walletId.replace("-", "").take(40)
            val entity = WalletEntity(
                id = walletId,
                name = name.ifBlank { "My Wallet" },
                address = mockAddress,
                encryptedPrivateKey = "encrypted:$walletId", // placeholder
                createdAt = System.currentTimeMillis(),
            )
            walletDao.insertWallet(entity)
            Result.Success(entity.toDomain())
        } catch (e: Exception) {
            Timber.e(e, "Failed to create wallet")
            Result.Error(e)
        }
    }

    override suspend fun importWallet(seedPhrase: String, password: String): Result<Wallet> {
        return try {
            // In production: validate seed, derive keys, encrypt with password
            val walletId = UUID.randomUUID().toString()
            val mockAddress = "0x" + walletId.replace("-", "").take(40)
            val entity = WalletEntity(
                id = walletId,
                name = "Imported Wallet",
                address = mockAddress,
                encryptedPrivateKey = "encrypted:$walletId", // placeholder
                createdAt = System.currentTimeMillis(),
            )
            walletDao.insertWallet(entity)
            Result.Success(entity.toDomain())
        } catch (e: Exception) {
            Timber.e(e, "Failed to import wallet")
            Result.Error(e)
        }
    }

    override fun getAssets(): Flow<List<Asset>> = walletDao.getAssets().map { list ->
        list.map { it.toDomain() }
    }

    override suspend fun refreshAssets(): Result<Unit> {
        return try {
            // Seed with demo assets when wallet is fresh
            val demoAssets = listOf(
                AssetEntity("eth", "Ethereum", "ETH", "", "1.25", "2450.00", 2.4, System.currentTimeMillis()),
                AssetEntity("btc", "Bitcoin", "BTC", "", "0.05", "62000.00", -0.8, System.currentTimeMillis()),
                AssetEntity("usdt", "Tether USD", "USDT", "", "500.00", "1.00", 0.01, System.currentTimeMillis()),
            )
            walletDao.insertAssets(demoAssets)
            Result.Success(Unit)
        } catch (e: Exception) {
            Timber.e(e, "Failed to refresh assets")
            Result.Error(e)
        }
    }

    override suspend fun getTotalBalanceUsd(): Result<Double> {
        return try {
            // In production, fetch from API
            Result.Success(3881.5)
        } catch (e: Exception) {
            Result.Error(e)
        }
    }

    private fun WalletEntity.toDomain() = Wallet(
        id = id,
        name = name,
        address = address,
        createdAt = createdAt,
    )

    private fun AssetEntity.toDomain() = Asset(
        id = id,
        name = name,
        symbol = symbol,
        iconUrl = iconUrl,
        balance = BigDecimal(balance),
        priceUsd = BigDecimal(priceUsd),
        change24hPercent = change24hPercent,
    )
}
