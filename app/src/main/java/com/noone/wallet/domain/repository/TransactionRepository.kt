package com.noone.wallet.domain.repository

import com.noone.wallet.domain.model.Transaction
import com.noone.wallet.util.Result
import kotlinx.coroutines.flow.Flow

interface TransactionRepository {
    fun getTransactions(): Flow<List<Transaction>>
    suspend fun refreshTransactions(): Result<Unit>
    suspend fun sendTransaction(
        toAddress: String,
        amount: String,
        assetId: String,
    ): Result<Transaction>
}
