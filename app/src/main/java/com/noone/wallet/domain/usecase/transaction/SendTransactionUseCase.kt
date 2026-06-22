package com.noone.wallet.domain.usecase.transaction

import com.noone.wallet.domain.model.Transaction
import com.noone.wallet.domain.repository.TransactionRepository
import com.noone.wallet.util.Result
import com.noone.wallet.util.isValidAddress
import javax.inject.Inject

class SendTransactionUseCase @Inject constructor(
    private val transactionRepository: TransactionRepository,
) {
    suspend operator fun invoke(
        toAddress: String,
        amount: String,
        assetId: String,
    ): Result<Transaction> {
        if (!toAddress.isValidAddress()) {
            return Result.Error(IllegalArgumentException("Invalid recipient address."))
        }
        val amountValue = amount.toBigDecimalOrNull()
        if (amountValue == null || amountValue <= java.math.BigDecimal.ZERO) {
            return Result.Error(IllegalArgumentException("Amount must be greater than zero."))
        }
        return transactionRepository.sendTransaction(toAddress, amount, assetId)
    }
}
