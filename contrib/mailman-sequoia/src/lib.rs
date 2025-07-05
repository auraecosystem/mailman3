// Copyright (C) 2023-2024 by the Free Software Foundation, Inc.
//
// This file is part of GNU Mailman.
//
// GNU Mailman is free software: you can redistribute it and/or modify it under
// the terms of the GNU General Public License as published by the Free
// Software Foundation, either version 3 of the License, or (at your option)
// any later version.
//
// GNU Mailman is distributed in the hope that it will be useful, but WITHOUT
// ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
// FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License for
// more details.
//
// You should have received a copy of the GNU General Public License along with
// GNU Mailman.  If not, see <https://www.gnu.org/licenses/>.

use std::io::Write;

use pyo3::prelude::*;

use sequoia_openpgp::{
    Cert,
    cert::raw::RawCert,
    parse::Parse,
    policy::StandardPolicy,
    serialize::{
        SerializeInto,
        stream::{
            Armorer,
            Encryptor2 as Encryptor,
            LiteralWriter,
            Message,
        },
    },
};

use sequoia_autocrypt::{
    AutocryptHeaders,
};

const POLICY: &StandardPolicy = &StandardPolicy::new();

/// Encrypts the given `plaintext` for the given `cert`.
#[pyfunction]
fn cert_fingerprint(cert: &[u8]) -> PyResult<String> {
    Ok(RawCert::from_bytes(&cert)?.fingerprint().to_string())
}

/// Encrypts the given `plaintext` for the given `cert`.
#[pyfunction]
fn encrypt_possible_for(cert: &[u8]) -> PyResult<()> {
    let cert = Cert::from_bytes(&cert)?;
    let found_one = cert.keys().with_policy(POLICY, None)
        .supported().alive().revoked(false).for_transport_encryption()
        .next().is_some();

    if ! found_one {
        return Err(anyhow::anyhow!("No suitable encryption subkey for {}",
                                   cert).into());
    }

    Ok(())
}

/// Encrypts the given `plaintext` for the given `cert`.
#[pyfunction]
fn encrypt_for(cert: &[u8], plaintext: &[u8]) -> PyResult<String> {
    let cert = Cert::from_bytes(&cert)?;

    let mut recipients = Vec::new();
    // Make sure we add at least one subkey from every
    // certificate.
    let mut found_one = false;
    for key in cert.keys().with_policy(POLICY, None)
        .supported().alive().revoked(false).for_transport_encryption()
    {
        recipients.push(key);
        found_one = true;
    }

    if ! found_one {
        return Err(anyhow::anyhow!("No suitable encryption subkey for {}",
                                   cert).into());
    }

    let mut buf = Vec::new();
    let message = Message::new(&mut buf);
    let message = Armorer::new(message).build()?;
    let message = Encryptor::for_recipients(message, recipients).build()?;
    let mut w = LiteralWriter::new(message).build()?;
    w.write_all(&plaintext)?;
    w.finalize()?;
    Ok(String::from_utf8(buf)?)
}

/// Parses an Autocrypt header.
///
/// Returns the value of the `addr` attribute, the normalized
/// `prefer-encrypt` setting, and the cert.
#[pyfunction]
fn parse_autocrypt_header(value: &str) -> PyResult<(String, String, Vec<u8>)> {
    // First, we construct a header from the value.
    let raw_header = format!("Autocrypt: {}", value);

    // Then, we can parse it.
    let header = AutocryptHeaders::from_bytes(raw_header.as_bytes())?
        .headers.pop()
        .ok_or(anyhow::anyhow!("No header parsed"))?;
    let prefer_encrypt = header.get("prefer-encrypt")
        .map(|attr| attr.value.as_str())
        .filter(|v| *v == "mutual") // The only mode we understand.
        .unwrap_or("nopreference")
        .to_string();
    let addr = header.get("addr")
        .map(|attr| attr.value.as_str())
        .ok_or(anyhow::anyhow!("No addr attribute"))?
        .to_string();
    let cert = header.key.as_ref()
        .ok_or(anyhow::anyhow!("No keydata attribute"))?
        .armored().to_vec()?;

    Ok((addr, prefer_encrypt, cert))
}

/// A Python module implemented in Rust.
#[pymodule]
fn mailman_sequoia(_py: Python<'_>, m: &PyModule) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(cert_fingerprint, m)?)?;
    m.add_function(wrap_pyfunction!(encrypt_possible_for, m)?)?;
    m.add_function(wrap_pyfunction!(encrypt_for, m)?)?;
    m.add_function(wrap_pyfunction!(parse_autocrypt_header, m)?)?;

    Ok(())
}
