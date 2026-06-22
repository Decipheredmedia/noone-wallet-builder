package com.noone.wallet

import com.noone.wallet.util.isValidAddress
import com.noone.wallet.util.shortenAddress
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ExtensionsTest {

    @Test
    fun `shortenAddress trims long address correctly`() {
        val address = "0x1234567890abcdef1234567890abcdef12345678"
        val shortened = address.shortenAddress()
        assertTrue(shortened.contains("…"))
        assertTrue(shortened.startsWith("0x1234"))
    }

    @Test
    fun `isValidAddress returns true for valid ETH address`() {
        assertTrue("0x1234567890abcdef1234567890abcdef12345678".isValidAddress())
    }

    @Test
    fun `isValidAddress returns false for invalid address`() {
        assertFalse("not-an-address".isValidAddress())
        assertFalse("0x1234".isValidAddress())
    }

    @Test
    fun `shortenAddress returns original if too short`() {
        val short = "0x1234"
        assertEquals(short, short.shortenAddress())
    }
}
