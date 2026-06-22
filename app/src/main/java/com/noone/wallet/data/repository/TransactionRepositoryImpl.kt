package com.noone.wallet.data.repository

import com.noone.wallet.data.local.dao.TransactionDao
import com.noone.wallet.data.local.entity.TransactionEntity
import com.noone.wallet.domain.model.Transaction
import com.noone.wallet.domain.model.TransactionStatus
import com.noone.wallet.domain.model.TransactionType
import com.noone.wallet.domain.repository.TransactionRepository
import com.noone.wallet.util.Result
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import timber.log.Timber
import java.math.BigDecimal
import java.util.UUID
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class TransactionRepositoryImpl @Inject constructor(
    private val transactionDao: TransactionDao,
) : TransactionRepository {

    override fun getTransactions(): Flow<List<Transaction>> =
        transactionDao.getTransactions().map { list -> list.map { it.toDomain() } }

    override suspend fun refreshTransactions(): Result<Unit> {
        return try {
            // Seed with demo transactions
            val now = System.currentTimeMillis() / 1000L
            val demos = listOf(
                TransactionEntity("tx1", "0xabc1", "RECEIVED", "CONFIRMED", "0.5", "ETH", "0x1234abcd", "0xmywallet", "0.002", now - 3600, 12),
                TransactionEntity("tx2", "0xabc2", "SENT", "CONFIRMED", "100.0", "USDT", "0xmywallet", "0x5678efgh", "0.003", now - 7200, 24),
                TransactionEntity("tx3", "0xabc3", "SENT", "PENDING", "0.01", "ETH", "0xmywallet", "0x9abc1234", "0.001", now - 300, 0),
            )
            transactionDao.insertTransactions(demos)
            Result.Success(Unit)
        } catch (e: Exception) {
            Timber.e(e, "Failed to refresh transactions")
            Result.Error(e)
        }
    }

    override suspend fun sendTransaction(
        toAddress: String,
        amount: String,
        assetId: String,
    ): Result<Transaction> {
        return try {
            val txId = UUID.randomUUID().toString()
            val entity = TransactionEntity(
                id = txId,
                hash = "0x" + txId.replace("-", ""),
                type = "SENT",
                status = "PENDING",
                amount = amount,
                symbol = assetId.uppercase(),
                fromAddress = "0xmywallet",
                toAddress = toAddress,
                fee = "0.002",
                timestamp = System.currentTimeMillis() / 1000L,
                confirmations = 0,
            )
            transactionDao.insertTransaction(entity)
            Result.Success(entity.toDomain())
        } catch (e: Exception) {
            Timber.e(e, "Failed to send transaction")
            Result.Error(e)
        }
    }

    private fun TransactionEntity.toDomain() = Transaction(
        id = id,
        hash = hash,
        type = if (type == "SENT") TransactionType.SENT else TransactionType.RECEIVED,
        status = when (status) {
            "CONFIRMED" -> TransactionStatus.CONFIRMED
            "FAILED" -> TransactionStatus.FAILED
            else -> TransactionStatus.PENDING
        },
        amount = BigDecimal(amount),
        symbol = symbol,
        fromAddress = fromAddress,
        toAddress = toAddress,
        fee = BigDecimal(fee),
        timestamp = timestamp,
        confirmations = confirmations,
    )
}
