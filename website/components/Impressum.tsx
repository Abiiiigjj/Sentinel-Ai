import React from 'react';

export const Impressum: React.FC = () => (
  <div className="max-w-3xl mx-auto px-4 py-16 text-gray-300">
    <h1 className="text-3xl font-bold text-white mb-8">Impressum</h1>

    <section className="mb-8">
      <h2 className="text-lg font-semibold text-white mb-2">Angaben gemäß § 5 TMG</h2>
      <p>Ahmet Sütcüoglu</p>
      <p>Leuschnerstr. 102</p>
      <p>34134 Kassel</p>
    </section>

    <section className="mb-8">
      <h2 className="text-lg font-semibold text-white mb-2">Kontakt</h2>
      <p>E-Mail: ahmet.sütcüoglu@gmail.com</p>
      <p>Telefon: 01787876682</p>
    </section>

    <section className="mb-8">
      <h2 className="text-lg font-semibold text-white mb-2">Umsatzsteuer-ID</h2>
      <p>
        Umsatzsteuer-Identifikationsnummer gemäß § 27 a Umsatzsteuergesetz:
        [UST-ID ODER STEUERNUMMER]
      </p>
    </section>

    <section className="mb-8">
      <h2 className="text-lg font-semibold text-white mb-2">Verantwortlich für den Inhalt nach § 18 Abs. 2 MStV</h2>
      <p>Ahmet Sütcüoglu</p>
      <p>Leuschnerstr. 102, 34134 Kassel</p>
    </section>

    <section className="text-sm text-gray-500 border-t border-white/10 pt-6">
      <p>
        Trotz sorgfältiger inhaltlicher Kontrolle übernehmen wir keine Haftung für die
        Inhalte externer Links. Für den Inhalt der verlinkten Seiten sind ausschließlich
        deren Betreiber verantwortlich.
      </p>
    </section>
  </div>
);
