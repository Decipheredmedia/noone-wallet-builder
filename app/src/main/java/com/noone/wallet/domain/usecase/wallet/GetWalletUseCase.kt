package com.noone.wallet.domain.usecase.wallet

import com.noone.wallet.domain.model.Wallet
import com.noone.wallet.domain.repository.WalletRepository
import kotlinx.coroutines.flow.Flow
import javax.inject.Inject

class GetWalletUseCase @Inject constructor(
    private val walletRepository: WalletRepository,
) {
    operator fun invoke(): Flow<Wallet?> = walletRepository.getWallet()
}
