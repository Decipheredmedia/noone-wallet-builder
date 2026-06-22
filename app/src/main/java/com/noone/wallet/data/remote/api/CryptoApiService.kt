package com.noone.wallet.data.remote.api

import com.noone.wallet.data.remote.dto.BalanceResponseDto
import com.noone.wallet.data.remote.dto.SendTransactionRequestDto
import com.noone.wallet.data.remote.dto.TransactionDto
import com.noone.wallet.data.remote.dto.TransactionListResponseDto
import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Path

interface CryptoApiService {

    @GET("v1/balance/{address}")
    suspend fun getBalance(
        @Path("address") address: String,
    ): Response<BalanceResponseDto>

    @GET("v1/transactions/{address}")
    suspend fun getTransactions(
        @Path("address") address: String,
    ): Response<TransactionListResponseDto>

    @POST("v1/transactions/send")
    suspend fun sendTransaction(
        @Body request: SendTransactionRequestDto,
    ): Response<TransactionDto>
}
