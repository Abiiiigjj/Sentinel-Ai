import React from 'react';

export const Datenschutz: React.FC = () => (
  <div className="max-w-3xl mx-auto px-4 py-16 text-gray-300">
    <h1 className="text-3xl font-bold text-white mb-8">Datenschutzerklärung</h1>

    <section className="mb-8">
      <h2 className="text-lg font-semibold text-white mb-2">1. Verantwortlicher (Art. 13 Abs. 1 lit. a DSGVO)</h2>
      <p>Ahmet Sütcüoglu</p>
      <p>Leuschnerstr. 102, 34134 Kassel</p>
      <p>E-Mail: ahmet.suetcueoglu@gmail.com</p>
    </section>

    <section className="mb-8">
      <h2 className="text-lg font-semibold text-white mb-2">2. Erhebung und Speicherung personenbezogener Daten</h2>
      <p>
        Diese Website ist eine rein statische Informationsseite. Es werden keine
        personenbezogenen Daten durch uns erhoben, gespeichert oder verarbeitet.
      </p>
      <p className="mt-2">
        Die Demo-Funktion (Live Simulation) kommuniziert ausschließlich mit einem
        lokal betriebenen Backend-System. Dabei verlassen keine Daten das lokale
        Gerät des Nutzers.
      </p>
    </section>

    <section className="mb-8">
      <h2 className="text-lg font-semibold text-white mb-2">3. Hosting</h2>
      <p>
        Diese Website wird gehostet bei: 1blu
      </p>
      <p className="mt-2">
        Beim Aufruf der Website werden durch den Hosting-Anbieter automatisch
        Verbindungsdaten (Server-Log-Files) erfasst. Dies umfasst: IP-Adresse,
        Datum und Uhrzeit des Abrufs, aufgerufene URL, übertragene Datenmenge,
        HTTP-Statuscode sowie Browsertyp und -version.
      </p>
      <p className="mt-2">
        Rechtsgrundlage: Art. 6 Abs. 1 lit. f DSGVO (berechtigtes Interesse an
        der technischen Bereitstellung der Website).
      </p>
    </section>

    <section className="mb-8">
      <h2 className="text-lg font-semibold text-white mb-2">4. Cookies</h2>
      <p>
        Diese Website verwendet keine Cookies und kein Tracking.
      </p>
    </section>

    <section className="mb-8">
      <h2 className="text-lg font-semibold text-white mb-2">5. Ihre Rechte (Art. 15–22 DSGVO)</h2>
      <p>Sie haben gegenüber uns folgende Rechte hinsichtlich der Sie betreffenden personenbezogenen Daten:</p>
      <ul className="list-disc list-inside mt-2 space-y-1">
        <li>Recht auf Auskunft (Art. 15 DSGVO)</li>
        <li>Recht auf Berichtigung (Art. 16 DSGVO)</li>
        <li>Recht auf Löschung (Art. 17 DSGVO)</li>
        <li>Recht auf Einschränkung der Verarbeitung (Art. 18 DSGVO)</li>
        <li>Recht auf Datenübertragbarkeit (Art. 20 DSGVO)</li>
        <li>Recht auf Widerspruch (Art. 21 DSGVO)</li>
      </ul>
      <p className="mt-2">
        Zur Ausübung Ihrer Rechte wenden Sie sich bitte an: [EMAIL]
      </p>
    </section>

    <section className="mb-8">
      <h2 className="text-lg font-semibold text-white mb-2">6. Beschwerderecht</h2>
      <p>
        Sie haben das Recht, sich bei einer Datenschutz-Aufsichtsbehörde über die
        Verarbeitung Ihrer personenbezogenen Daten durch uns zu beschweren.
        Zuständige Behörde für Hessen:{' '}
        <a
          href="https://datenschutz.hessen.de"
          className="text-brand-400 hover:underline"
          target="_blank"
          rel="noopener noreferrer"
        >
          Der Hessische Beauftragte für Datenschutz und Informationsfreiheit (HBDI)
        </a>
      </p>
    </section>

    <p className="text-sm text-gray-500 border-t border-white/10 pt-6">
      Stand: {new Date().toLocaleDateString('de-DE', { month: 'long', year: 'numeric' })}
    </p>
  </div>
);
